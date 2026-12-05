from django.contrib.auth import get_user_model
from django.test import TestCase

from modules.organizations.application.exceptions import (
    InsufficientRole,
    InvalidMembershipOperation,
    MembershipRequired,
    OrganizationNotFound,
)
from modules.organizations.application.organization_service import OrganizationService
from modules.organizations.models import OrganizationMembership

User = get_user_model()
Role = OrganizationMembership.Role


class OrganizationServiceTests(TestCase):
    def setUp(self):
        self.service = OrganizationService()
        self.owner = User.objects.create_user(username="owner", password="password")
        self.admin = User.objects.create_user(username="admin", password="password")
        self.member = User.objects.create_user(username="member", password="password")
        self.outsider = User.objects.create_user(username="outsider", password="password")

        self.organization = self.service.create(self.owner, name="Acme Studio")
        self.service.add_member(
            self.owner,
            self.organization.pk,
            user_id=self.admin.pk,
            role=Role.ADMIN,
        )
        self.service.add_member(
            self.admin,
            self.organization.pk,
            user_id=self.member.pk,
            role=Role.MEMBER,
        )

    def test_create_makes_creator_owner_and_generates_slug(self):
        self.assertEqual(self.organization.slug, "acme-studio")
        self.assertEqual(self.organization.created_by, self.owner)
        self.assertTrue(
            OrganizationMembership.objects.filter(
                organization=self.organization, user=self.owner, role=Role.OWNER
            ).exists()
        )

    def test_create_accepts_explicit_slug_and_deduplicates_generated_slug(self):
        self.service.create(
            self.outsider, name="Acme Studio", slug="custom-workspace"
        )
        duplicate = self.service.create(self.outsider, name="Acme Studio")
        self.assertTrue(
            OrganizationMembership.objects.filter(
                organization__slug="custom-workspace",
                user=self.outsider,
                role=Role.OWNER,
            ).exists()
        )
        self.assertEqual(duplicate.slug, "acme-studio-2")

    def test_list_for_user_only_returns_member_organizations(self):
        self.service.create(self.outsider, name="Outsider Org")
        self.assertEqual(
            list(self.service.list_for_user(self.owner)), [self.organization]
        )
        self.assertEqual(
            [org.name for org in self.service.list_for_user(self.outsider)],
            ["Outsider Org"],
        )

    def test_get_for_user_rejects_non_members_and_missing_organizations(self):
        with self.assertRaises(MembershipRequired):
            self.service.get_for_user(self.outsider, self.organization.pk)
        with self.assertRaises(OrganizationNotFound):
            self.service.get_for_user(self.owner, 9999)

    def test_admins_can_add_members_but_not_admins(self):
        extra = User.objects.create_user(username="extra", password="password")
        created = self.service.add_member(
            self.admin,
            self.organization.pk,
            user_id=extra.pk,
            role=Role.MEMBER,
        )
        self.assertEqual(created.role, Role.MEMBER)
        with self.assertRaises(InsufficientRole):
            self.service.add_member(
                self.admin,
                self.organization.pk,
                user_id=extra.pk + 1,
                role=Role.ADMIN,
            )

    def test_members_cannot_add_other_members(self):
        extra = User.objects.create_user(username="extra", password="password")
        with self.assertRaises(InsufficientRole):
            self.service.add_member(
                self.member,
                self.organization.pk,
                user_id=extra.pk,
                role=Role.MEMBER,
            )

    def test_duplicate_membership_is_rejected(self):
        with self.assertRaises(InvalidMembershipOperation):
            self.service.add_member(
                self.owner,
                self.organization.pk,
                user_id=self.member.pk,
                role=Role.MEMBER,
            )

    def test_only_owner_can_change_roles(self):
        with self.assertRaises(InsufficientRole):
            self.service.change_role(
                self.admin,
                self.organization.pk,
                user_id=self.member.pk,
                role=Role.ADMIN,
            )
        changed = self.service.change_role(
            self.owner,
            self.organization.pk,
            user_id=self.member.pk,
            role=Role.ADMIN,
        )
        self.assertEqual(changed.role, Role.ADMIN)

    def test_owner_cannot_change_own_role_or_assign_owner(self):
        with self.assertRaises(InvalidMembershipOperation):
            self.service.change_role(
                self.owner,
                self.organization.pk,
                user_id=self.owner.pk,
                role=Role.MEMBER,
            )
        with self.assertRaises(InvalidMembershipOperation):
            self.service.change_role(
                self.owner,
                self.organization.pk,
                user_id=self.member.pk,
                role=Role.OWNER,
            )

    def test_member_removal_respects_role_hierarchy(self):
        self.service.remove_member(
            self.admin, self.organization.pk, user_id=self.member.pk
        )
        self.assertFalse(
            OrganizationMembership.objects.filter(
                organization=self.organization, user=self.member
            ).exists()
        )
        with self.assertRaises(InsufficientRole):
            self.service.remove_member(
                self.admin, self.organization.pk, user_id=self.admin.pk
            )
        with self.assertRaises(InvalidMembershipOperation):
            self.service.remove_member(
                self.owner, self.organization.pk, user_id=self.owner.pk
            )
