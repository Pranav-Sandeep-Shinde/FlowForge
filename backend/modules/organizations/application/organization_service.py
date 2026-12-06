"""Organization and membership operations with tenant and role enforcement."""

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils.text import slugify

from modules.organizations.models import Organization, OrganizationMembership

from .exceptions import (
    InvalidMembershipOperation,
    OrganizationNotFound,
)
from .rbac import (
    Role,
    can_manage_members,
    can_change_roles,
    require_membership,
    require_role,
)

ASSIGNABLE_ROLES = (Role.ADMIN, Role.MEMBER)
ASSIGNABLE_ROLE_VALUES = {role.value for role in ASSIGNABLE_ROLES}
_SLUG_MAX_LENGTH = Organization._meta.get_field("slug").max_length


class OrganizationService:
    """Application boundary for workspaces and their memberships.

    Every operation accepts the acting user so tenant visibility and role
    checks stay in one place instead of being repeated in API views.
    """

    @transaction.atomic
    def create(self, creator, *, name, slug=None):
        cleaned_name = (name or "").strip()
        if not cleaned_name:
            raise InvalidMembershipOperation("Organization name is required.")

        for _ in range(5):
            candidate = slug or self._generate_slug(cleaned_name)
            try:
                with transaction.atomic():
                    organization = Organization(
                        name=cleaned_name, slug=candidate, created_by=creator
                    )
                    organization.full_clean()
                    organization.save()
                    OrganizationMembership.objects.create(
                        organization=organization,
                        user=creator,
                        role=Role.OWNER,
                    )
                return organization
            except IntegrityError:
                if slug:
                    raise InvalidMembershipOperation("Organization slug already exists.")
                # Generated slug collided under concurrency; retry.
                continue
        raise InvalidMembershipOperation("Could not allocate a unique organization slug.")

    def list_for_user(self, user):
        """Return only organizations the user actually belongs to."""
        return Organization.objects.filter(memberships__user=user)

    def get_for_user(self, user, organization_id):
        organization = self._get_organization(organization_id)
        require_membership(user, organization_id)
        return organization

    @transaction.atomic
    def update(self, actor, organization_id, *, name=None, slug=None):
        membership = require_membership(actor, organization_id)
        require_role(membership, {Role.OWNER, Role.ADMIN}, "Only owners and admins can update organizations.")
        organization = self._get_organization(organization_id)
        if name is not None:
            cleaned = name.strip()
            if not cleaned:
                raise InvalidMembershipOperation("Organization name is required.")
            organization.name = cleaned
        if slug is not None:
            organization.slug = slug
        try:
            organization.full_clean()
            organization.save()
        except IntegrityError as exc:
            raise InvalidMembershipOperation("Organization slug already exists.") from exc
        return organization

    @transaction.atomic
    def delete(self, actor, organization_id):
        membership = require_membership(actor, organization_id)
        require_role(membership, {Role.OWNER}, "Only owners can delete organizations.")
        organization = self._get_organization(organization_id)
        organization.delete()

    def list_members(self, user, organization_id):
        self._get_organization(organization_id)
        require_membership(user, organization_id)
        return OrganizationMembership.objects.select_related("user").filter(
            organization_id=organization_id
        )

    @transaction.atomic
    def add_member(self, actor, organization_id, *, user_id=None, username=None, role):
        actor_membership = require_membership(actor, organization_id)
        if not can_manage_members(actor_membership):
            require_role(actor_membership, {Role.OWNER, Role.ADMIN}, "Members cannot add other members.")
        if role not in ASSIGNABLE_ROLE_VALUES:
            raise InvalidMembershipOperation("That role cannot be assigned through this API.")
        if actor_membership.role == Role.ADMIN and role != Role.MEMBER:
            require_role(actor_membership, {Role.OWNER}, "Admins can only add members.")

        user = self._get_user(user_id=user_id, username=username)
        if OrganizationMembership.objects.filter(
            organization_id=organization_id, user=user
        ).exists():
            raise InvalidMembershipOperation("User is already a member of this organization.")

        membership = OrganizationMembership(
            organization_id=organization_id, user=user, role=role
        )
        membership.full_clean()
        membership.save()
        return membership

    @transaction.atomic
    def change_role(self, actor, organization_id, *, user_id, role):
        actor_membership = require_membership(actor, organization_id)
        if not can_change_roles(actor_membership):
            require_role(actor_membership, {Role.OWNER}, "Only owners can change member roles.")
        if role not in ASSIGNABLE_ROLE_VALUES:
            raise InvalidMembershipOperation("That role cannot be assigned through this API.")
        if user_id == actor.pk:
            raise InvalidMembershipOperation("Owners cannot change their own role.")

        target = self._get_membership_for_update(organization_id, user_id)
        target.role = role
        target.full_clean()
        target.save(update_fields=["role"])
        return target

    @transaction.atomic
    def remove_member(self, actor, organization_id, *, user_id):
        actor_membership = require_membership(actor, organization_id)
        target = self._get_membership_for_update(organization_id, user_id)

        if target.role == Role.OWNER:
            raise InvalidMembershipOperation("The organization owner cannot be removed.")
        can_remove = actor_membership.role == Role.OWNER or (
            actor_membership.role == Role.ADMIN and target.role == Role.MEMBER
        )
        if not can_remove:
            require_role(actor_membership, {Role.OWNER}, "You do not have permission to remove this member.")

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
    def _get_user(user_id=None, username=None):
        qs = get_user_model().objects.all()
        if user_id is not None:
            user = qs.filter(pk=user_id).first()
        elif username:
            user = qs.filter(username=username).first()
        else:
            user = None
        if user is None:
            raise InvalidMembershipOperation("User does not exist.")
        return user

    @staticmethod
    def _get_membership_for_update(organization_id, user_id):
        membership = (
            OrganizationMembership.objects.select_for_update()
            .filter(organization_id=organization_id, user_id=user_id)
            .first()
        )
        if membership is None:
            raise InvalidMembershipOperation("User is not a member of this organization.")
        return membership
