from rest_framework import serializers

from modules.executions.models import NodeExecution, WorkflowExecution


class NodeExecutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = NodeExecution
        fields = (
            "id",
            "node_id_snapshot",
            "node_type",
            "node_name",
            "status",
            "input_data",
            "output_data",
            "error",
            "started_at",
            "finished_at",
            "created_at",
        )
        read_only_fields = fields


class WorkflowExecutionSerializer(serializers.ModelSerializer):
    node_executions = NodeExecutionSerializer(many=True, read_only=True)

    class Meta:
        model = WorkflowExecution
        fields = (
            "id",
            "organization_id",
            "workflow_id",
            "triggered_by_id",
            "trigger_type",
            "status",
            "input_payload",
            "output",
            "error",
            "created_at",
            "started_at",
            "finished_at",
            "node_executions",
        )
        read_only_fields = fields


class TriggerExecutionSerializer(serializers.Serializer):
    input_payload = serializers.JSONField(required=False, default=dict)
