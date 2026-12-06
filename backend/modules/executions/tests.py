from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from modules.organizations.models import Organization, OrganizationMembership
from modules.workflows.models import Workflow, WorkflowEdge, WorkflowNode

User = get_user_model()


class ExecutionApiTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="password")
        self.member = User.objects.create_user(username="member", password="password")
        self.org = Organization.objects.create(name="Acme", slug="acme", created_by=self.owner)
        OrganizationMembership.objects.create(
            organization=self.org, user=self.owner, role=OrganizationMembership.Role.OWNER
        )
        OrganizationMembership.objects.create(
            organization=self.org, user=self.member, role=OrganizationMembership.Role.MEMBER
        )
        self.workflow = Workflow.objects.create(
            organization=self.org, created_by=self.owner, name="Flow"
        )
        start = WorkflowNode.objects.create(
            workflow=self.workflow,
            node_type="manual_trigger",
            name="Start",
            configuration={"payload": {"hello": "world"}},
        )
        cond = WorkflowNode.objects.create(
            workflow=self.workflow,
            node_type="condition",
            name="Check",
            configuration={"field": "input.hello", "operator": "==", "value": "world"},
        )
        WorkflowEdge.objects.create(source_node=start, target_node=cond)

    def test_manual_trigger_creates_execution(self):
        self.client.force_authenticate(self.owner)
        url = reverse(
            "execution-list",
            kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk},
        )
        resp = self.client.post(url, {"input_payload": {"hello": "world"}}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["status"], "succeeded")
        self.assertEqual(len(resp.data["node_executions"]), 2)

    def test_member_cannot_trigger(self):
        self.client.force_authenticate(self.member)
        url = reverse(
            "execution-list",
            kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk},
        )
        resp = self.client.post(url, {"input_payload": {}}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_list_and_detail(self):
        self.client.force_authenticate(self.owner)
        list_url = reverse(
            "execution-list",
            kwargs={"organization_id": self.org.pk, "workflow_id": self.workflow.pk},
        )
        create = self.client.post(list_url, {"input_payload": {}}, format="json")
        self.assertEqual(create.status_code, status.HTTP_201_CREATED)
        listing = self.client.get(list_url)
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual(len(listing.data), 1)
        detail = self.client.get(
            reverse(
                "execution-detail",
                kwargs={
                    "organization_id": self.org.pk,
                    "workflow_id": self.workflow.pk,
                    "execution_id": create.data["id"],
                },
            )
        )
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data["id"], create.data["id"])
