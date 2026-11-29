from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from rest_framework.test import APIClient
from rest_framework import status
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

STATION_URL = reverse("station:station-list")
TOKEN_URL = reverse("user:token_obtain_pair")
TEST_ANON_RATES = {"anon": "2/minute"}
TEST_USER_RATES = {"user": "2/minute"}


class AnonThrottlingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        cache.clear()

    @patch.object(AnonRateThrottle, "THROTTLE_RATES", TEST_ANON_RATES)
    def test_anon_throttled_after_limit(self):
        payload = {
            "email": "user@mai.com",
            "password": "123456",
        }

        for _ in range(2):
            response = self.client.post(TOKEN_URL, payload)
        response = self.client.post(TOKEN_URL, payload)

        self.assertEqual(
            response.status_code, status.HTTP_429_TOO_MANY_REQUESTS
        )


class UserThrottlingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        cache.clear()
        user = get_user_model().objects.create_user(
            "user@test.com", "testpass"
        )
        self.client.force_authenticate(user)

    @patch.object(UserRateThrottle, "THROTTLE_RATES", TEST_USER_RATES)
    def test_user_throttled_after_limit(self):
        for _ in range(2):
            response = self.client.get(STATION_URL)
            self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.get(STATION_URL)

        self.assertEqual(
            response.status_code, status.HTTP_429_TOO_MANY_REQUESTS
        )
