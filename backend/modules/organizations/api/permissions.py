"""DRF permission classes for organization-scoped endpoints."""

from rest_framework.permissions import BasePermission

from modules.organizations.application.exceptions import MembershipRequired
from modules.organizations.application.rbac import require_membership
from modules.organizations.models import Organization


class IsOrganizationMember(BasePermission):
    """Allows access only to users who belong to the URL organization."""

    message = "You are not a member of this organization."

    def has_permission(self, request, view):
        organization_id = view.kwargs.get("organization_id")
        if organization_id is None:
            return True
        try:
            membership = require_membership(request.user, organization_id)
        except MembershipRequired:
            # Preserve 404 for nonexistent orgs; hide existence only by returning 403
            # when org exists but user is not a member.
            if not Organization.objects.filter(pk=organization_id).exists():
                return True
            return False
        request.organization_membership = membership
        return True
