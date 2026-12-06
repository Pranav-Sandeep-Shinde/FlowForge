"""Role-based access control for organization-scoped resources.

This module is the single source of truth for tenant membership and role
decisions. Services and API permissions should delegate to it instead of
encoding role strings inline.
"""

from modules.organizations.models import OrganizationMembership

from .exceptions import InsufficientRole, MembershipRequired

Role = OrganizationMembership.Role

# Ordered from least to most privileged for comparison helpers.
ROLE_RANK = {
    Role.MEMBER: 1,
    Role.ADMIN: 2,
    Role.OWNER: 3,
}


def role_satisfies(role, minimum_role):
    """Return True when role is at least as privileged as minimum_role."""
    return ROLE_RANK.get(role, 0) >= ROLE_RANK[minimum_role]


def require_membership(user, organization_id):
    """Return the user's membership or raise a domain error."""
    membership = OrganizationMembership.objects.filter(
        organization_id=organization_id, user=user
    ).select_related("organization").first()
    if membership is None:
        raise MembershipRequired("You are not a member of this organization.")
    return membership


def require_role(membership, allowed_roles, message):
    """Enforce an explicit role allow-list."""
    if membership.role not in allowed_roles:
        raise InsufficientRole(message)
    return membership


def can_view_organization(membership):
    return membership is not None


def can_manage_members(membership):
    return membership.role in {Role.OWNER, Role.ADMIN}


def can_change_roles(membership):
    return membership.role == Role.OWNER


def can_manage_workflows(membership):
    return membership.role in {Role.OWNER, Role.ADMIN}


def can_execute_workflows(membership):
    # Execution is a privileged action; members can view but not run/mutate.
    return membership.role in {Role.OWNER, Role.ADMIN}


def can_read_workflows(membership):
    return membership is not None
