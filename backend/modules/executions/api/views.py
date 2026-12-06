from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.executions.application.execution_service import ExecutionService
from modules.executions.application.exceptions import (
    ExecutionAccessDenied,
    ExecutionNotFound,
    InvalidExecutionRequest,
)
from modules.organizations.api.permissions import IsOrganizationMember
from modules.organizations.application.exceptions import InsufficientRole, MembershipRequired, OrganizationNotFound

from .serializers import TriggerExecutionSerializer, WorkflowExecutionSerializer


class ExecutionAPIView(APIView):
    permission_classes = [IsAuthenticated, IsOrganizationMember]

    @property
    def service(self):
        return ExecutionService()

    def handle_exception(self, exc):
        if isinstance(exc, (ExecutionNotFound, OrganizationNotFound)):
            from rest_framework.exceptions import NotFound
            exc = NotFound("Not found.")
        elif isinstance(exc, (ExecutionAccessDenied, MembershipRequired, InsufficientRole)):
            from rest_framework.exceptions import PermissionDenied
            exc = PermissionDenied(str(exc))
        elif isinstance(exc, InvalidExecutionRequest):
            from rest_framework.exceptions import ValidationError
            exc = ValidationError({"detail": str(exc)})
        return super().handle_exception(exc)


class ExecutionListTriggerView(ExecutionAPIView):
    def get(self, request, organization_id, workflow_id):
        executions = self.service.list_executions(request.user, organization_id, workflow_id)
        return Response(WorkflowExecutionSerializer(executions, many=True).data)

    def post(self, request, organization_id, workflow_id):
        payload = TriggerExecutionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        execution = self.service.trigger_manual(
            request.user,
            organization_id,
            workflow_id,
            input_payload=payload.validated_data.get("input_payload", {}),
        )
        return Response(WorkflowExecutionSerializer(execution).data, status=status.HTTP_201_CREATED)


class ExecutionDetailView(ExecutionAPIView):
    def get(self, request, organization_id, workflow_id, execution_id):
        execution = self.service.get_execution(request.user, organization_id, workflow_id, execution_id)
        return Response(WorkflowExecutionSerializer(execution).data)
