from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from modules.organizations.models import Organization, OrganizationMembership
from modules.workflows.models import Workflow, WorkflowEdge, WorkflowNode

User = get_user_model()
Role = OrganizationMembership.Role


class WorkflowApiTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(username="owner", password="password")
        self.admin = User.objects.create_user(username="admin", password="password")
        self.member = User.objects.create_user(username="member", password="password")
        self.outsider = User.objects.create_user(username="outsider", password="password")

        self.org = Organization.objects.create(name="Acme", slug="acme", created_by=self.owner)
        self.other_org = Organization.objects.create(name="Other", slug="other", created_by=self.outsider)
        OrganizationMembership.objects.create(organization=self.org, user=self.owner, role=Role.OWNER)
        OrganizationMembership.objects.create(organization=self.org, user=self.admin, role=Role.ADMIN)
        OrganizationMembership.objects.create(organization=self.org, user=self.member, role=Role.MEMBER)
        OrganizationMembership.objects.create(organization=self.other_org, user=self.outsider, role=Role.OWNER)

        self.workflow = Workflow.objects.create(
            organization=self.org, created_by=self.owner, name="Lead intake", description="desc"
        )
        self.other_workflow = Workflow.objects.create(
            organization=self.other_org, created_by=self.outsider, name="Other workflow"
        )

    def url(self, name, **kwargs):
        kwargs.setdefault("organization_id", self.org.pk)
        return reverse(name, kwargs=kwargs)

    def test_auth_required(self):
        response = self.client.get(self.url("workflow-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_list_is_scoped_to_membership(self):
        self.client.force_authenticate(self.member)
        response = self.client.get(self.url("workflow-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([w["name"] for w in response.data], ["Lead intake"])

        self.client.force_authenticate(self.outsider)
        denied = self.client.get(self.url("workflow-list"))
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

    def test_member_cannot_create_but_admin_can(self):
        payload = {"name": "New flow", "description": "d"}
        self.client.force_authenticate(self.member)
        denied = self.client.post(self.url("workflow-list"), payload, format="json")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.admin)
        ok = self.client.post(self.url("workflow-list"), payload, format="json")
        self.assertEqual(ok.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ok.data["name"], "New flow")
        self.assertEqual(ok.data["organization_id"], self.org.pk)
        self.assertEqual(ok.data["created_by_id"], self.admin.pk)

    def test_get_update_delete_workflow(self):
        detail = self.url("workflow-detail", workflow_id=self.workflow.pk)
        self.client.force_authenticate(self.member)
        get_resp = self.client.get(detail)
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)

        denied = self.client.patch(detail, {"name": "x"}, format="json")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.owner)
        patched = self.client.patch(detail, {"name": "Renamed", "description": "new"}, format="json")
        self.assertEqual(patched.status_code, status.HTTP_200_OK)
        self.assertEqual(patched.data["name"], "Renamed")

        deleted = self.client.delete(detail)
        self.assertEqual(deleted.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Workflow.objects.filter(pk=self.workflow.pk).exists())

    def test_cross_tenant_workflow_access_is_denied(self):
        # outsider owns other_org but tries to read Acme workflow by id
        self.client.force_authenticate(self.outsider)
        resp = self.client.get(
            reverse(
                "workflow-detail",
                kwargs={"organization_id": self.other_org.pk, "workflow_id": self.workflow.pk},
            )
        )
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_graph_put_and_get_round_trip(self):
        self.client.force_authenticate(self.admin)
        url = self.url("workflow-graph", workflow_id=self.workflow.pk)
        payload = {
            "nodes": [
                {
                    "id": "11111111-1111-1111-1111-111111111111",
                    "node_type": "manual_trigger",
                    "name": "Start",
                    "configuration": {"label": "go"},
                    "position_x": 10,
                    "position_y": 20,
                },
                {
                    "id": "22222222-2222-2222-2222-222222222222",
                    "node_type": "http_request",
                    "name": "Fetch",
                    "configuration": {},
                    "position_x": 100,
                    "position_y": 20,
                },
            ],
            "edges": [
                {
                    "source_node_id": "11111111-1111-1111-1111-111111111111",
                    "target_node_id": "22222222-2222-2222-2222-222222222222",
                    "source_handle": "out",
                    "target_handle": "in",
                }
            ],
        }
        put = self.client.put(url, payload, format="json")
        self.assertEqual(put.status_code, status.HTTP_200_OK)
        self.assertEqual(len(put.data["nodes"]), 2)
        self.assertEqual(len(put.data["edges"]), 1)
        self.assertEqual(put.data["edges"][0]["source_handle"], "out")

        get = self.client.get(url)
        self.assertEqual(get.status_code, status.HTTP_200_OK)
        self.assertEqual(len(get.data["nodes"]), 2)
        self.assertEqual(len(get.data["edges"]), 1)

        # replace graph with empty graph
        empty = self.client.put(url, {"nodes": [], "edges": []}, format="json")
        self.assertEqual(empty.status_code, status.HTTP_200_OK)
        self.assertEqual(empty.data["nodes"], [])
        self.assertEqual(WorkflowNode.objects.filter(workflow=self.workflow).count(), 0)
        self.assertEqual(WorkflowEdge.objects.filter(source_node__workflow=self.workflow).count(), 0)

    def test_graph_rejects_invalid_edge_endpoint(self):
        self.client.force_authenticate(self.owner)
        url = self.url("workflow-graph", workflow_id=self.workflow.pk)
        payload = {
            "nodes": [
                {"id": "11111111-1111-1111-1111-111111111111", "node_type": "manual_trigger", "name": "Start", "configuration": {}}
            ],
            "edges": [
                {
                    "source_node_id": "11111111-1111-1111-1111-111111111111",
                    "target_node_id": "33333333-3333-3333-3333-333333333333",
                }
            ],
        }
        resp = self.client.put(url, payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(WorkflowNode.objects.filter(workflow=self.workflow).count(), 0)

    def test_member_cannot_save_graph(self):
        self.client.force_authenticate(self.member)
        url = self.url("workflow-graph", workflow_id=self.workflow.pk)
        resp = self.client.put(url, {"nodes": [], "edges": []}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_non_member_cannot_read_graph(self):
        self.client.force_authenticate(self.outsider)
        url = self.url("workflow-graph", workflow_id=self.workflow.pk)
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
