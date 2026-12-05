from django.urls import path

from .views import WorkflowDetailView, WorkflowGraphView, WorkflowListCreateView

urlpatterns = [
    path("", WorkflowListCreateView.as_view(), name="workflow-list"),
    path("<uuid:workflow_id>/", WorkflowDetailView.as_view(), name="workflow-detail"),
    path("<uuid:workflow_id>/graph/", WorkflowGraphView.as_view(), name="workflow-graph"),
]
