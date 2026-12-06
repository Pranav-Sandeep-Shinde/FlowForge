from django.urls import include, path

from .views import (
    WorkflowDetailView,
    WorkflowGraphView,
    WorkflowListCreateView,
    WorkflowSnapshotDetailView,
    WorkflowSnapshotListCreateView,
    WorkflowSnapshotRestoreView,
)

urlpatterns = [
    path("", WorkflowListCreateView.as_view(), name="workflow-list"),
    path("<uuid:workflow_id>/", WorkflowDetailView.as_view(), name="workflow-detail"),
    path("<uuid:workflow_id>/graph/", WorkflowGraphView.as_view(), name="workflow-graph"),
    path("<uuid:workflow_id>/snapshots/", WorkflowSnapshotListCreateView.as_view(), name="workflow-snapshot-list"),
    path("<uuid:workflow_id>/snapshots/<uuid:snapshot_id>/", WorkflowSnapshotDetailView.as_view(), name="workflow-snapshot-detail"),
    path("<uuid:workflow_id>/snapshots/<uuid:snapshot_id>/restore/", WorkflowSnapshotRestoreView.as_view(), name="workflow-snapshot-restore"),
    path("<uuid:workflow_id>/executions/", include("modules.executions.api.urls")),
]
