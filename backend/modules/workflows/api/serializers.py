from rest_framework import serializers

from modules.workflows.models import Workflow, WorkflowEdge, WorkflowNode, WorkflowSnapshot


class WorkflowSerializer(serializers.ModelSerializer):
    class Meta:
        model = Workflow
        fields = (
            "id",
            "organization_id",
            "name",
            "description",
            "created_by_id",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class WorkflowCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150, trim_whitespace=True)
    description = serializers.CharField(required=False, allow_blank=True, default="")


class WorkflowUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150, trim_whitespace=True, required=False)
    description = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("At least one field must be provided.")
        return attrs


class WorkflowNodeSerializer(serializers.Serializer):
    id = serializers.UUIDField(required=False)
    node_type = serializers.CharField(max_length=100)
    name = serializers.CharField(max_length=150)
    configuration = serializers.JSONField(required=False, default=dict)
    position_x = serializers.FloatField(required=False, default=0)
    position_y = serializers.FloatField(required=False, default=0)

    def validate_configuration(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Node configuration must be a JSON object.")
        return value


class WorkflowEdgeSerializer(serializers.Serializer):
    id = serializers.UUIDField(required=False)
    source_node_id = serializers.UUIDField()
    target_node_id = serializers.UUIDField()
    source_handle = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default=""
    )
    target_handle = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default=""
    )


class WorkflowGraphSerializer(serializers.Serializer):
    nodes = WorkflowNodeSerializer(many=True)
    edges = WorkflowEdgeSerializer(many=True)


class WorkflowSnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkflowSnapshot
        fields = (
            "id",
            "workflow_id",
            "version",
            "name",
            "description",
            "graph",
            "created_by_id",
            "created_at",
        )
        read_only_fields = fields
