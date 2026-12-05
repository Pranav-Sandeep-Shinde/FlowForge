from django.urls import include, path

from .views import (
    OrganizationDetailView,
    OrganizationListCreateView,
    OrganizationMemberDetailView,
    OrganizationMemberListView,
)

urlpatterns = [
    path("", OrganizationListCreateView.as_view(), name="organization-list"),
    path(
        "<int:organization_id>/",
        OrganizationDetailView.as_view(),
        name="organization-detail",
    ),
    path(
        "<int:organization_id>/members/",
        OrganizationMemberListView.as_view(),
        name="organization-member-list",
    ),
    path(
        "<int:organization_id>/members/<int:user_id>/",
        OrganizationMemberDetailView.as_view(),
        name="organization-member-detail",
    ),
    path(
        "<int:organization_id>/workflows/",
        include("modules.workflows.api.urls"),
    ),
]
