import threading

from django.db import close_old_connections, transaction
from django.utils import timezone

from modules.executions.models import NodeExecution, WorkflowExecution
from modules.organizations.application.rbac import (
    Role,
    can_manage_workflows,
    require_membership,
    require_role,
)
from modules.workflows.models import Workflow, WorkflowEdge, WorkflowNode

from .engine import NodeExecutionError, execute_node
from .exceptions import ExecutionAccessDenied, ExecutionNotFound, InvalidExecutionRequest

MUTATING_ROLES = {Role.OWNER, Role.ADMIN}


class ExecutionService:
    def list_executions(self, user, organization_id, workflow_id):
        require_membership(user, organization_id)
        workflow = self._get_workflow(organization_id, workflow_id)
        return WorkflowExecution.objects.filter(workflow=workflow)

    def get_execution(self, user, organization_id, workflow_id, execution_id):
        require_membership(user, organization_id)
        workflow = self._get_workflow(organization_id, workflow_id)
        try:
            return WorkflowExecution.objects.prefetch_related("node_executions").get(
                pk=execution_id, workflow=workflow, organization_id=organization_id
            )
        except WorkflowExecution.DoesNotExist as exc:
            raise ExecutionNotFound("Execution not found.") from exc

    @transaction.atomic
    def trigger_manual(self, user, organization_id, workflow_id, *, input_payload=None, run_async=False):
        membership = require_membership(user, organization_id)
        if not can_manage_workflows(membership):
            require_role(membership, MUTATING_ROLES, "Only owners and admins can run workflows.")

        workflow = self._get_workflow(organization_id, workflow_id)
        nodes = list(WorkflowNode.objects.filter(workflow=workflow))
        edges = list(WorkflowEdge.objects.filter(source_node__workflow=workflow).select_related("source_node", "target_node"))

        if not nodes:
            raise InvalidExecutionRequest("Workflow has no nodes to execute.")

        execution = WorkflowExecution.objects.create(
            organization_id=organization_id,
            workflow=workflow,
            triggered_by=user,
            trigger_type=WorkflowExecution.TriggerType.MANUAL,
            status=WorkflowExecution.Status.QUEUED,
            input_payload=input_payload or {},
        )

        if run_async:
            transaction.on_commit(lambda: self._start_background_run(execution.pk))
            return execution

        self._run(execution, nodes, edges)
        execution.refresh_from_db()
        return execution

    def _start_background_run(self, execution_id):
        def runner():
            close_old_connections()
            try:
                execution = WorkflowExecution.objects.get(pk=execution_id)
                nodes = list(WorkflowNode.objects.filter(workflow_id=execution.workflow_id))
                edges = list(
                    WorkflowEdge.objects.filter(source_node__workflow_id=execution.workflow_id)
                    .select_related("source_node", "target_node")
                )
                self._run(execution, nodes, edges)
            finally:
                close_old_connections()

        thread = threading.Thread(target=runner, daemon=True, name=f"wf-exec-{execution_id}")
        thread.start()

    def _run(self, execution: WorkflowExecution, nodes, edges):
        execution.status = WorkflowExecution.Status.RUNNING
        execution.started_at = timezone.now()
        execution.save(update_fields=["status", "started_at"])

        node_by_id = {str(n.pk): n for n in nodes}
        outgoing = {}
        for e in edges:
            outgoing.setdefault(str(e.source_node_id), []).append(e)

        # Determine start nodes: manual_trigger nodes, else nodes with no incoming edges.
        incoming_ids = {str(e.target_node_id) for e in edges}
        start_nodes = [n for n in nodes if n.node_type == "manual_trigger"]
        if not start_nodes:
            start_nodes = [n for n in nodes if str(n.pk) not in incoming_ids]
        if not start_nodes:
            start_nodes = nodes[:1]

        context = {"input": execution.input_payload or {}, "nodes": {}}
        visited = 0
        max_steps = max(20, len(nodes) * 5)
        queue = [str(n.pk) for n in start_nodes]
        final_output = {}
        failed = False

        while queue and visited < max_steps:
            current_id = queue.pop(0)
            node = node_by_id.get(current_id)
            if node is None:
                continue
            visited += 1

            node_exec = NodeExecution.objects.create(
                execution=execution,
                node=node,
                node_id_snapshot=node.pk,
                node_type=node.node_type,
                node_name=node.name,
                status=NodeExecution.Status.RUNNING,
                input_data=context.get("input", {}),
                started_at=timezone.now(),
            )
            try:
                output = execute_node(node, context)
                node_exec.status = NodeExecution.Status.SUCCEEDED
                node_exec.output_data = output if isinstance(output, dict) else {"value": output}
                node_exec.finished_at = timezone.now()
                node_exec.save(update_fields=["status", "output_data", "finished_at"])
            except NodeExecutionError as exc:
                node_exec.status = NodeExecution.Status.FAILED
                node_exec.error = str(exc)
                node_exec.finished_at = timezone.now()
                node_exec.save(update_fields=["status", "error", "finished_at"])
                execution.status = WorkflowExecution.Status.FAILED
                execution.error = str(exc)
                execution.finished_at = timezone.now()
                execution.output = {"failed_node": node.name}
                execution.save(update_fields=["status", "error", "finished_at", "output"])
                failed = True
                break
            except Exception as exc:
                node_exec.status = NodeExecution.Status.FAILED
                node_exec.error = f"Unexpected error: {exc}"
                node_exec.finished_at = timezone.now()
                node_exec.save(update_fields=["status", "error", "finished_at"])
                execution.status = WorkflowExecution.Status.FAILED
                execution.error = str(exc)
                execution.finished_at = timezone.now()
                execution.output = {"failed_node": node.name}
                execution.save(update_fields=["status", "error", "finished_at", "output"])
                failed = True
                break

            context["nodes"][str(node.pk)] = node_exec.output_data
            context["last"] = node_exec.output_data
            final_output[node.name] = node_exec.output_data

            next_edges = outgoing.get(current_id, [])
            if node.node_type == "condition":
                result = bool((node_exec.output_data or {}).get("result"))
                wanted = "true" if result else "false"
                # Prefer matching handle; if no handles used, fall back to first/second by convention.
                matched = [e for e in next_edges if (e.source_handle or "").lower() == wanted]
                if not matched and next_edges:
                    # no explicit handles: take all for true, none for false
                    matched = next_edges if result else []
                for e in matched:
                    queue.append(str(e.target_node_id))
            else:
                for e in next_edges:
                    queue.append(str(e.target_node_id))

        if failed:
            return execution

        if visited >= max_steps:
            execution.status = WorkflowExecution.Status.FAILED
            execution.error = "Execution exceeded maximum step limit (possible cycle)."
            execution.finished_at = timezone.now()
            execution.output = final_output
            execution.save(update_fields=["status", "error", "finished_at", "output"])
            return execution

        execution.status = WorkflowExecution.Status.SUCCEEDED
        execution.finished_at = timezone.now()
        execution.output = final_output
        execution.save(update_fields=["status", "finished_at", "output"])
        return execution

    @staticmethod
    def _get_workflow(organization_id, workflow_id):
        try:
            return Workflow.objects.get(pk=workflow_id, organization_id=organization_id)
        except Workflow.DoesNotExist as exc:
            raise ExecutionNotFound("Workflow not found.") from exc
