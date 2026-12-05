from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.workflows.application.workflow_service import WorkflowService

from .exceptions import translate_domain_error
from .serializers import (
    WorkflowCreateSerializer,
    WorkflowGraphSerializer,
    WorkflowNodeSerializer,
    WorkflowEdgeSerializer,
    WorkflowSerializer,
    WorkflowUpdateSerializer,
)


class WorkflowAPIView(APIView):
    @property
    def service(self):
        return WorkflowService()

    def handle_exception(self, exc):
        translated = translate_domain_error(exc)
        return super().handle_exception(translated if translated is not None else exc)


class WorkflowListCreateView(WorkflowAPIView):
    def get(self, request, organization_id):
        workflows = self.service.list_workflows(request.user, organization_id)
        return Response(WorkflowSerializer(workflows, many=True).data)

    def post(self, request, organization_id):
        payload = WorkflowCreateSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        workflow = self.service.create_workflow(
            request.user, organization_id, **payload.validated_data
        )
        return Response(WorkflowSerializer(workflow).data, status=status.HTTP_201_CREATED)


class WorkflowDetailView(WorkflowAPIView):
    def get(self, request, organization_id, workflow_id):
        workflow = self.service.get_workflow(request.user, organization_id, workflow_id)
        return Response(WorkflowSerializer(workflow).data)

    def patch(self, request, organization_id, workflow_id):
        payload = WorkflowUpdateSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        workflow = self.service.update_workflow(
            request.user, organization_id, workflow_id, **payload.validated_data
        )
        return Response(WorkflowSerializer(workflow).data)

    def delete(self, request, organization_id, workflow_id):
        self.service.delete_workflow(request.user, organization_id, workflow_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class WorkflowGraphView(WorkflowAPIView):
    def get(self, request, organization_id, workflow_id):
        workflow, nodes, edges = self.service.get_graph(
            request.user, organization_id, workflow_id
        )
        return Response(
            {
                "workflow": WorkflowSerializer(workflow).data,
                "nodes": WorkflowNodeSerializer(nodes, many=True).data,
                "edges": WorkflowEdgeSerializer(edges, many=True).data,
            }
        )

    def put(self, request, organization_id, workflow_id):
        payload = WorkflowGraphSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        workflow, nodes, edges = self.service.replace_graph(
            request.user,
            organization_id,
            workflow_id,
            nodes=payload.validated_data["nodes"],
            edges=payload.validated_data["edges"],
        )
        return Response(
            {
                "workflow": WorkflowSerializer(workflow).data,
                "nodes": WorkflowNodeSerializer(nodes, many=True).data,
                "edges": WorkflowEdgeSerializer(edges, many=True).data,
            }
        )
