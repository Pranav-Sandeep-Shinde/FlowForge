from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from modules.organizations.models import Organization, OrganizationMembership
from modules.workflows.models import Workflow, WorkflowNode

User = get_user_model()
Role = OrganizationMembership.Role


class WorkflowSnapshotApiTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="password")
        self.member = User.objects.create_user(username="member", password="password")
        self.outsider = User.objects.create_user(username="outsider", password="password")
        self.org = Organization.objects.create(name="Acme", slug="acme", created_by=self.owner)
        OrganizationMembership.objects.create(organization=self.org, user=self.owner, role=Role.OWNER)
        OrganizationMembership.objects.create(organization=self.org, user=self.member, role=Role.MEMBER)
        self.workflow = Workflow.objects.create(organization=self.org, created_by=self.owner, name="Flow", description="d")
        WorkflowNode.objects.create(workflow=self.workflow, node_type="manual_trigger", name="Start", configuration={}, position_x=1, position_y=2)

    def test_create_list_get_snapshot(self):
        self.client.force_authenticate(self.owner)
        create = self.client.post(
            reverse("workflow-snapshot-list", kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk})
        )
        self.assertEqual(create.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create.data["version"], 1)
        self.assertEqual(len(create.data["graph"]["nodes"]), 1)

        listing = self.client.get(
            reverse("workflow-snapshot-list", kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk})
        )
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual(len(listing.data), 1)

        detail = self.client.get(
            reverse("workflow-snapshot-detail", kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk, "snapshot_id": create.data["id"]})
        )
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data["name"], "Flow")

    def test_member_cannot_create_snapshot_but_can_view(self):
        self.client.force_authenticate(self.member)
        denied = self.client.post(
            reverse("workflow-snapshot-list", kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk})
        )
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)
        ok = self.client.get(
            reverse("workflow-snapshot-list", kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk})
        )
        self.assertEqual(ok.status_code, status.HTTP_200_OK)

    def test_restore_snapshot_restores_graph_and_metadata(self):
        self.client.force_authenticate(self.owner)
        snap = self.client.post(
            reverse("workflow-snapshot-list", kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk})
        ).data
        # mutate graph
        self.client.put(
            reverse("workflow-graph", kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk}),
            {"nodes": [], "edges": []},
            format="json",
        )
        self.client.patch(
            reverse("workflow-detail", kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk}),
            {"name": "Changed"},
            format="json",
        )
        restored = self.client.post(
            reverse("workflow-snapshot-restore", kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk, "snapshot_id": snap["id"]})
        )
        self.assertEqual(restored.status_code, status.HTTP_200_OK)
        self.assertEqual(restored.data["workflow"]["name"], "Flow")
        self.assertEqual(len(restored.data["nodes"]), 1)

    def test_outsider_cannot_access_snapshots(self):
        self.client.force_authenticate(self.outsider)
        resp = self.client.get(
            reverse("workflow-snapshot-list", kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk})
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
