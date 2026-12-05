"""Organization and membership operations with tenant and role enforcement."""

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils.text import slugify

from modules.organizations.models import Organization, OrganizationMembership

from .exceptions import (
    InsufficientRole,
    InvalidMembershipOperation,
    MembershipRequired,
    OrganizationNotFound,
)

Role = OrganizationMembership.Role
ASSIGNABLE_ROLES = (Role.ADMIN, Role.MEMBER)
ASSIGNABLE_ROLE_VALUES = {role.value for role in ASSIGNABLE_ROLES}
_SLUG_MAX_LENGTH = Organization._meta.get_field("slug").max_length


class OrganizationService:
    """Application boundary for workspaces and their memberships.

    Every operation accepts the acting user so tenant visibility and role
    checks stay in one place instead of being repeated in API views.
    """

    def create(self, creator, *, name, slug=None):
        cleaned_name = (name or "").strip()
        if not cleaned_name:
            raise InvalidMembershipOperation("Organization name is required.")
        if slug is None:
            slug = self._generate_slug(cleaned_name)

        with transaction.atomic():
            organization = Organization(
                name=cleaned_name, slug=slug, created_by=creator
            )
            organization.full_clean()
            organization.save()
            OrganizationMembership.objects.create(
                organization=organization,
                user=creator,
                role=Role.OWNER,
            )
        return organization

    def list_for_user(self, user):
        """Return only organizations the user actually belongs to."""
        return Organization.objects.filter(memberships__user=user)

    def get_for_user(self, user, organization_id):
        organization = self._get_organization(organization_id)
        self._require_membership(user, organization_id)
        return organization

    def list_members(self, user, organization_id):
        self._get_organization(organization_id)
        self._require_membership(user, organization_id)
        return OrganizationMembership.objects.select_related("user").filter(
            organization_id=organization_id
        )

    def add_member(self, actor, organization_id, *, user_id, role):
        actor_membership = self._require_membership(actor, organization_id)
        if role not in ASSIGNABLE_ROLE_VALUES:
            raise InsufficientRole("That role cannot be assigned through this API.")
        if actor_membership.role == Role.MEMBER:
            raise InsufficientRole("Members cannot add other members.")
        if actor_membership.role == Role.ADMIN and role != Role.MEMBER:
            raise InsufficientRole("Admins can only add members.")

        user = self._get_user(user_id)
        if OrganizationMembership.objects.filter(
            organization_id=organization_id, user=user
        ).exists():
            raise InvalidMembershipOperation(
                "User is already a member of this organization."
            )

        membership = OrganizationMembership(
            organization_id=organization_id, user=user, role=role
        )
        membership.full_clean()
        membership.save()
        return membership

    def change_role(self, actor, organization_id, *, user_id, role):
        actor_membership = self._require_membership(actor, organization_id)
        if actor_membership.role != Role.OWNER:
            raise InsufficientRole("Only owners can change member roles.")
        if role not in ASSIGNABLE_ROLE_VALUES:
            raise InvalidMembershipOperation(
                "That role cannot be assigned through this API."
            )
        if user_id == actor.pk:
            raise InvalidMembershipOperation("Owners cannot change their own role.")

        target = self._get_membership(organization_id, user_id)
        target.role = role
        target.full_clean()
        target.save(update_fields=["role"])
        return target

    def remove_member(self, actor, organization_id, *, user_id):
        actor_membership = self._require_membership(actor, organization_id)
        target = self._get_membership(organization_id, user_id)

        if target.role == Role.OWNER:
            raise InvalidMembershipOperation(
                "The organization owner cannot be removed."
            )
        can_remove = actor_membership.role == Role.OWNER or (
            actor_membership.role == Role.ADMIN and target.role == Role.MEMBER
        )
        if not can_remove:
            raise InsufficientRole(
                "You do not have permission to remove this member."
            )

        target.delete()
        return target

    @staticmethod
    def _generate_slug(name):
        """Build a unique slug, leaving room for a numeric suffix."""
        base = (slugify(name) or "organization")[: _SLUG_MAX_LENGTH - 10]
        candidate = base
        suffix = 2
        while Organization.objects.filter(slug=candidate).exists():
            candidate = f"{base}-{suffix}"
            suffix += 1
        return candidate

    @staticmethod
    def _get_organization(organization_id):
        try:
            return Organization.objects.get(pk=organization_id)
        except Organization.DoesNotExist as exc:
            raise OrganizationNotFound("Organization not found.") from exc

    @staticmethod
    def _get_user(user_id):
        user = get_user_model().objects.filter(pk=user_id).first()
        if user is None:
            raise InvalidMembershipOperation("User does not exist.")
        return user

    @staticmethod
    def _get_membership(organization_id, user_id):
        membership = OrganizationMembership.objects.filter(
            organization_id=organization_id, user_id=user_id
        ).first()
        if membership is None:
            raise InvalidMembershipOperation(
                "User is not a member of this organization."
            )
        return membership

    @staticmethod
    def _require_membership(user, organization_id):
        membership = OrganizationMembership.objects.filter(
            organization_id=organization_id, user=user
        ).first()
        if membership is None:
            raise MembershipRequired(
                "You are not a member of this organization."
            )
        return membership
