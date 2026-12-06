"""Tenant-safe workflow and graph operations."""

from django.db import transaction
from django.db.models import Max

from modules.organizations.application.organization_service import OrganizationService
from modules.organizations.application.rbac import (
    Role,
    require_membership,
)
from modules.workflows.models import Workflow, WorkflowEdge, WorkflowNode, WorkflowSnapshot

from .exceptions import InvalidWorkflowOperation, WorkflowAccessDenied, WorkflowNotFound

MUTATING_ROLES = {Role.OWNER, Role.ADMIN}


class WorkflowService:
    """Application boundary for workflow definitions and their graphs.

    All reads and writes are scoped through organization membership so a caller
    cannot access a workflow by ID outside their tenant.
    """

    def __init__(self, organization_service=None):
        self.organization_service = organization_service or OrganizationService()

    def list_workflows(self, user, organization_id):
        require_membership(user, organization_id)
        return Workflow.objects.filter(organization_id=organization_id)

    @transaction.atomic
    def create_workflow(self, user, organization_id, *, name, description=""):
        membership = require_membership(user, organization_id)
        self._require_mutation_role(membership)
        cleaned_name = (name or "").strip()
        if not cleaned_name:
            raise InvalidWorkflowOperation("Workflow name is required.")
        workflow = Workflow(
            organization_id=organization_id,
            created_by=user,
            name=cleaned_name,
            description=description or "",
        )
        workflow.full_clean()
        workflow.save()
        return workflow

    def get_workflow(self, user, organization_id, workflow_id):
        require_membership(user, organization_id)
        return self._get_workflow(organization_id, workflow_id)

    def get_graph(self, user, organization_id, workflow_id):
        workflow = self.get_workflow(user, organization_id, workflow_id)
        nodes = WorkflowNode.objects.filter(workflow=workflow)
        edges = WorkflowEdge.objects.filter(source_node__workflow=workflow).select_related(
            "source_node", "target_node"
        )
        return workflow, nodes, edges

    @transaction.atomic
    def update_workflow(self, user, organization_id, workflow_id, *, name=None, description=None):
        membership = require_membership(user, organization_id)
        self._require_mutation_role(membership)
        workflow = self._get_workflow(organization_id, workflow_id)
        if name is not None:
            cleaned_name = name.strip()
            if not cleaned_name:
                raise InvalidWorkflowOperation("Workflow name is required.")
            workflow.name = cleaned_name
        if description is not None:
            workflow.description = description
        workflow.full_clean()
        workflow.save()
        return workflow

    @transaction.atomic
    def delete_workflow(self, user, organization_id, workflow_id):
        membership = require_membership(user, organization_id)
        self._require_mutation_role(membership)
        workflow = self._get_workflow(organization_id, workflow_id)
        workflow.delete()

    @transaction.atomic
    def replace_graph(self, user, organization_id, workflow_id, *, nodes, edges):
        """Replace a workflow's graph as a single tenant-scoped operation.

        The caller provides the full desired graph. Existing nodes/edges are
        removed and recreated so the persisted graph exactly matches the input.
        Edge endpoints are referenced by node IDs from the payload and must all
        belong to that payload.
        """
        membership = require_membership(user, organization_id)
        self._require_mutation_role(membership)
        workflow = self._get_workflow(organization_id, workflow_id)
        return self._replace_graph(workflow, nodes=nodes, edges=edges)

    def _replace_graph(self, workflow, *, nodes, edges):
        WorkflowEdge.objects.filter(source_node__workflow=workflow).delete()
        WorkflowNode.objects.filter(workflow=workflow).delete()

        node_map = {}
        for item in nodes:
            node_id = item.get("id")
            node = WorkflowNode(
                id=node_id,
                workflow=workflow,
                node_type=item["node_type"],
                name=item["name"],
                configuration=item.get("configuration") or {},
                position_x=item.get("position_x", 0),
                position_y=item.get("position_y", 0),
            )
            node.full_clean()
            node.save()
            node_map[str(node.pk)] = node

        created_edges = []
        for item in edges:
            source_id = str(item["source_node_id"])
            target_id = str(item["target_node_id"])
            source_node = node_map.get(source_id)
            target_node = node_map.get(target_id)
            if source_node is None or target_node is None:
                raise InvalidWorkflowOperation(
                    "Edge endpoints must reference nodes in this workflow graph payload."
                )
            edge = WorkflowEdge(
                id=item.get("id"),
                source_node=source_node,
                target_node=target_node,
                source_handle=item.get("source_handle", ""),
                target_handle=item.get("target_handle", ""),
            )
            edge.full_clean()
            edge.save()
            created_edges.append(edge)

        return workflow, list(node_map.values()), created_edges

    def list_snapshots(self, user, organization_id, workflow_id):
        require_membership(user, organization_id)
        workflow = self._get_workflow(organization_id, workflow_id)
        return WorkflowSnapshot.objects.filter(workflow=workflow)

    @transaction.atomic
    def create_snapshot(self, user, organization_id, workflow_id):
        membership = require_membership(user, organization_id)
        self._require_mutation_role(membership)
        workflow = self._get_workflow(organization_id, workflow_id)
        nodes = list(
            WorkflowNode.objects.filter(workflow=workflow).values(
                "id", "node_type", "name", "configuration", "position_x", "position_y"
            )
        )
        edges = list(
            WorkflowEdge.objects.filter(source_node__workflow=workflow).values(
                "id", "source_node_id", "target_node_id", "source_handle", "target_handle"
            )
        )
        # normalize UUIDs for JSON storage
        for n in nodes:
            n["id"] = str(n["id"])
        for e in edges:
            e["id"] = str(e["id"])
            e["source_node_id"] = str(e["source_node_id"])
            e["target_node_id"] = str(e["target_node_id"])

        latest = WorkflowSnapshot.objects.filter(workflow=workflow).aggregate(Max("version"))["version__max"] or 0
        snapshot = WorkflowSnapshot(
            workflow=workflow,
            version=latest + 1,
            name=workflow.name,
            description=workflow.description,
            graph={"nodes": nodes, "edges": edges},
            created_by=user,
        )
        snapshot.full_clean()
        snapshot.save()
        return snapshot

    def get_snapshot(self, user, organization_id, workflow_id, snapshot_id):
        require_membership(user, organization_id)
        workflow = self._get_workflow(organization_id, workflow_id)
        try:
            return WorkflowSnapshot.objects.get(pk=snapshot_id, workflow=workflow)
        except WorkflowSnapshot.DoesNotExist as exc:
            raise WorkflowNotFound("Workflow snapshot not found.") from exc

    @transaction.atomic
    def restore_snapshot(self, user, organization_id, workflow_id, snapshot_id):
        membership = require_membership(user, organization_id)
        self._require_mutation_role(membership)
        workflow = self._get_workflow(organization_id, workflow_id)
        try:
            snapshot = WorkflowSnapshot.objects.select_for_update().get(pk=snapshot_id, workflow=workflow)
        except WorkflowSnapshot.DoesNotExist as exc:
            raise WorkflowNotFound("Workflow snapshot not found.") from exc

        graph = snapshot.graph or {}
        nodes = graph.get("nodes", [])
        edges = graph.get("edges", [])
        # restore metadata too
        workflow.name = snapshot.name
        workflow.description = snapshot.description
        workflow.full_clean()
        workflow.save(update_fields=["name", "description", "updated_at"])
        self._replace_graph(workflow, nodes=nodes, edges=edges)
        return workflow, snapshot

    @staticmethod
    def _require_mutation_role(membership):
        if membership.role not in MUTATING_ROLES:
            raise WorkflowAccessDenied(
                "Only owners and admins can modify workflows."
            )

    @staticmethod
    def _get_workflow(organization_id, workflow_id):
        try:
            return Workflow.objects.get(pk=workflow_id, organization_id=organization_id)
        except Workflow.DoesNotExist as exc:
            raise WorkflowNotFound("Workflow not found.") from exc
