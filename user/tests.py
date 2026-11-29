from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from rest_framework.test import APIClient
from rest_framework import status

REGISTER_URL = reverse("user:create")
TOKEN_URL = reverse("user:token_obtain_pair")
TOKEN_REFRESH_URL = reverse("user:token_refresh")
ME_URL = reverse("user:manage")


class RegisterTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_user(self):

        payload = {"email": "user@test.com", "password": "testpass123"}

        res = self.client.post(REGISTER_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        user = get_user_model().objects.get(email="user@test.com")

        self.assertTrue(user.check_password(payload["password"]))
        self.assertNotIn("password", res.data)

    def test_register_short_password_returns_400(self):
        res = self.client.post(
            REGISTER_URL, {"email": "test123@email.com", "password": "123"}
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)


class TokenTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.email = "user@test.com"
        self.password = "testpass123"
        get_user_model().objects.create_user(self.email, self.password)

    def test_get_token_pair(self):
        res = self.client.post(
            TOKEN_URL, {"email": self.email, "password": self.password}
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)

    def test_wrong_password_returns_401(self):
        res = self.client.post(
            TOKEN_URL, {"email": self.email, "password": "123"}
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token(self):
        res = self.client.post(
            TOKEN_URL, {"email": self.email, "password": self.password}
        )
        refresh = res.data["refresh"]

        res = self.client.post(TOKEN_REFRESH_URL, {"refresh": refresh})

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)


class MeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.email = "user@test.com"
        self.password = "testpass123"
        get_user_model().objects.create_user(self.email, self.password)

    def test_me_with_token(self):
        res = self.client.post(
            TOKEN_URL, {"email": self.email, "password": self.password}
        )

        access = res.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        res = self.client.get(ME_URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["email"], self.email)

    def test_me_without_token_returns_401(self):
        res = self.client.get(ME_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_with_invalid_token_returns_401(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer abc")
        res = self.client.get(ME_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_update_password(self):
        res = self.client.post(
            TOKEN_URL, {"email": self.email, "password": self.password}
        )
        access = res.data["access"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        res = self.client.patch(ME_URL, {"password": "newpass123"})

        self.assertEqual(res.status_code, status.HTTP_200_OK)

        user = get_user_model().objects.get(email=self.email)

        self.assertTrue(user.check_password("newpass123"))
