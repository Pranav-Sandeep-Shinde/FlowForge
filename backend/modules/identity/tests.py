from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class IdentityApiTests(APITestCase):
    def test_register_login_me_logout_flow(self):
        register = self.client.post(
            reverse("identity-register"),
            {"username": "alice", "email": "a@example.com", "password": "password123"},
            format="json",
        )
        self.assertEqual(register.status_code, status.HTTP_201_CREATED)
        self.assertEqual(register.data["username"], "alice")

        me = self.client.get(reverse("identity-me"))
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data["username"], "alice")

        logout = self.client.post(reverse("identity-logout"))
        self.assertEqual(logout.status_code, status.HTTP_204_NO_CONTENT)

        me_after = self.client.get(reverse("identity-me"))
        self.assertEqual(me_after.status_code, status.HTTP_403_FORBIDDEN)

        login = self.client.post(
            reverse("identity-login"),
            {"username": "alice", "password": "password123"},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.assertEqual(login.data["username"], "alice")

    def test_register_rejects_duplicate_username(self):
        User.objects.create_user(username="alice", password="password123")
        response = self.client.post(
            reverse("identity-register"),
            {"username": "alice", "password": "password123"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_rejects_invalid_credentials(self):
        User.objects.create_user(username="alice", password="password123")
        response = self.client.post(
            reverse("identity-login"),
            {"username": "alice", "password": "wrong"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
