from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from rest_framework.test import APIClient
from rest_framework import status
from sqlparse.filters import others

from station.models import Order, Ticket
from station.tests.helpers import sample_journey

ORDER_URL = reverse("station:order-list")


def sample_order(user, journey, cargo=1, seat=1):
    order = Order.objects.create(user=user)
    Ticket.objects.create(order=order, journey=journey, cargo=cargo, seat=seat)
    return order


class UnauthenticatedOrderApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_auth_required(self):
        res = self.client.get(ORDER_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedOrderApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "user@test.com", "testpass"
        )
        self.client.force_authenticate(self.user)
        self.journey = sample_journey()

    def test_create_order(self):
        payload = {
            "tickets": [
                {"journey": self.journey.id, "cargo": 1, "seat": 1},
                {"journey": self.journey.id, "cargo": 2, "seat": 2},
            ],
        }
        res = self.client.post(ORDER_URL, payload, format="json")

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Order.objects.filter(user=self.user).count(), 1)
        self.assertEqual(
            Ticket.objects.filter(journey=self.journey).count(), 2
        )

    def test_duplicate_ticket_in_one_order_returns_400(self):
        payload = {
            "tickets": [
                {"journey": self.journey.id, "cargo": 1, "seat": 1},
                {"journey": self.journey.id, "cargo": 1, "seat": 1},
            ],
        }

        res = self.client.post(ORDER_URL, payload, format="json")

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 0)

    def test_already_taken_seat_returns_400(self):
        self.user_1 = get_user_model().objects.create_user(
            "user_1@test.com", "testpass1"
        )
        sample_order(self.user_1, self.journey, cargo=1, seat=1)

        payload = {
            "tickets": [{"journey": self.journey.id, "cargo": 1, "seat": 1}]
        }

        res = self.client.post(ORDER_URL, payload, format="json")

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_only_own_orders(self):
        own_order = sample_order(self.user, self.journey, seat=1)
        user_1 = get_user_model().objects.create_user(
            "user_1@test.com", "testpass1"
        )
        other_order = sample_order(user_1, self.journey, cargo=1, seat=4)

        res = self.client.get(ORDER_URL)

        orders = {order["id"] for order in res.data["results"]}

        self.assertIn(own_order.id, orders)
        self.assertNotIn(other_order.id, orders)
