from django.urls import path

from .views import ExecutionDetailView, ExecutionListTriggerView

urlpatterns = [
    path("", ExecutionListTriggerView.as_view(), name="execution-list"),
    path("<uuid:execution_id>/", ExecutionDetailView.as_view(), name="execution-detail"),
]
