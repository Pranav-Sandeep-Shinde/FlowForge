from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from modules.organizations.models import Organization, OrganizationMembership

User = get_user_model()
Role = OrganizationMembership.Role


class OrganizationApiTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(username="owner", password="password")
        self.admin = User.objects.create_user(username="admin", password="password")
        self.member = User.objects.create_user(username="member", password="password")
        self.outsider = User.objects.create_user(username="outsider", password="password")

        self.organization = Organization.objects.create(
            name="Acme", slug="acme", created_by=self.owner
        )
        OrganizationMembership.objects.create(
            organization=self.organization, user=self.owner, role=Role.OWNER
        )
        OrganizationMembership.objects.create(
            organization=self.organization, user=self.admin, role=Role.ADMIN
        )
        OrganizationMembership.objects.create(
            organization=self.organization, user=self.member, role=Role.MEMBER
        )

    def test_anonymous_requests_are_rejected(self):
        response = self.client.get(reverse("organization-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_authenticated_user_can_create_organization_and_becomes_owner(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.post(
            reverse("organization-list"), {"name": "New Workspace"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["slug"], "new-workspace")
        self.assertTrue(
            OrganizationMembership.objects.filter(
                organization_id=response.data["id"],
                user=self.outsider,
                role=Role.OWNER,
            ).exists()
        )

    def test_list_only_returns_organizations_the_user_belongs_to(self):
        self.client.force_authenticate(self.owner)
        owner_response = self.client.get(reverse("organization-list"))
        self.assertEqual(owner_response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["slug"] for item in owner_response.data], ["acme"])

        self.client.force_authenticate(self.outsider)
        outsider_response = self.client.get(reverse("organization-list"))
        self.assertEqual(outsider_response.data, [])

    def test_non_member_cannot_read_organization_or_members(self):
        self.client.force_authenticate(self.outsider)
        detail = self.client.get(
            reverse("organization-detail", args=[self.organization.pk])
        )
        members = self.client.get(
            reverse("organization-member-list", args=[self.organization.pk])
        )
        self.assertEqual(detail.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(members.status_code, status.HTTP_403_FORBIDDEN)

    def test_member_can_list_members(self):
        self.client.force_authenticate(self.member)
        response = self.client.get(
            reverse("organization-member-list", args=[self.organization.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)

    def test_owner_can_add_member_and_member_cannot(self):
        self.client.force_authenticate(self.owner)
        url = reverse("organization-member-list", args=[self.organization.pk])
        response = self.client.post(
            url, {"user_id": self.outsider.pk, "role": Role.MEMBER}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            OrganizationMembership.objects.filter(
                organization=self.organization, user=self.outsider
            ).exists()
        )

        self.client.force_authenticate(self.member)
        denied = self.client.post(
            url,
            {"user_id": self.outsider.pk + 1, "role": Role.MEMBER},
            format="json",
        )
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_role_cannot_be_assigned_through_the_api(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("organization-member-list", args=[self.organization.pk]),
            {"user_id": self.outsider.pk, "role": Role.OWNER},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_owner_can_change_role_but_admin_cannot(self):
        url = reverse(
            "organization-member-detail",
            args=[self.organization.pk, self.member.pk],
        )
        self.client.force_authenticate(self.owner)
        allowed = self.client.patch(url, {"role": Role.ADMIN}, format="json")
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)
        self.member.refresh_from_db()
        membership = OrganizationMembership.objects.get(
            organization=self.organization, user=self.member
        )
        self.assertEqual(membership.role, Role.ADMIN)

        self.client.force_authenticate(self.admin)
        denied = self.client.patch(url, {"role": Role.MEMBER}, format="json")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_remove_member(self):
        self.client.force_authenticate(self.owner)
        response = self.client.delete(
            reverse(
                "organization-member-detail",
                args=[self.organization.pk, self.member.pk],
            )
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            OrganizationMembership.objects.filter(
                organization=self.organization, user=self.member
            ).exists()
        )

    def test_missing_organization_returns_404(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("organization-detail", args=[9999]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
