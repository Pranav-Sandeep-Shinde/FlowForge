from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from modules.organizations.models import Organization, OrganizationMembership

User = get_user_model()
Role = OrganizationMembership.Role


class OrganizationCrudApiTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="password")
        self.admin = User.objects.create_user(username="admin", password="password")
        self.member = User.objects.create_user(username="member", password="password")
        self.org = Organization.objects.create(name="Acme", slug="acme", created_by=self.owner)
        OrganizationMembership.objects.create(organization=self.org, user=self.owner, role=Role.OWNER)
        OrganizationMembership.objects.create(organization=self.org, user=self.admin, role=Role.ADMIN)
        OrganizationMembership.objects.create(organization=self.org, user=self.member, role=Role.MEMBER)

    def test_admin_can_update_org_but_member_cannot(self):
        url = reverse("organization-detail", args=[self.org.pk])
        self.client.force_authenticate(self.member)
        denied = self.client.patch(url, {"name": "Nope"}, format="json")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.admin)
        ok = self.client.patch(url, {"name": "Renamed", "slug": "renamed"}, format="json")
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.org.refresh_from_db()
        self.assertEqual(self.org.name, "Renamed")
        self.assertEqual(self.org.slug, "renamed")

    def test_only_owner_can_delete_org(self):
        url = reverse("organization-detail", args=[self.org.pk])
        self.client.force_authenticate(self.admin)
        denied = self.client.delete(url)
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.owner)
        ok = self.client.delete(url)
        self.assertEqual(ok.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Organization.objects.filter(pk=self.org.pk).exists())
