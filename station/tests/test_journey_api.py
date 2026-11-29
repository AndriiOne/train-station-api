from datetime import datetime, timezone

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from rest_framework.test import APIClient
from rest_framework import status

from station.models import Crew, Journey
from station.tests.helpers import (
    sample_station,
    sample_route,
    sample_train,
    sample_journey,
)

JOURNEY_URL = reverse("station:journey-list")


def detail_url(journey_id):
    return reverse("station:journey-detail", args=[journey_id])


class UnauthenticatedJourneyApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_auth_required(self):
        res = self.client.get(JOURNEY_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedJourneyApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "test@test.com",
            "testpass",
        )
        self.client.force_authenticate(self.user)

    def test_list_journeys(self):
        sample_journey()
        sample_journey()

        res = self.client.get(JOURNEY_URL)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data["results"]), 2)

    def test_filter_by_date(self):
        journey_1 = sample_journey(
            departure_time=datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc),
            arrival_time=datetime(2026, 12, 2, 9, 0, tzinfo=timezone.utc),
        )
        journey_2 = sample_journey(
            departure_time=datetime(2026, 12, 4, 9, 0, tzinfo=timezone.utc),
            arrival_time=datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc),
        )
        res = self.client.get(JOURNEY_URL, {"date": "2026-12-01"})

        journeys = {journey["id"] for journey in res.data["results"]}

        self.assertIn(journey_1.id, journeys)
        self.assertNotIn(journey_2.id, journeys)

    def test_filter_by_source(self):
        journey_1 = sample_journey(
            route=sample_route(source=sample_station(name="Kharkiv")),
        )
        journey_2 = sample_journey(
            route=sample_route(source=sample_station(name="Odesa")),
        )

        res = self.client.get(JOURNEY_URL, {"source": "odesa"})

        journeys = {journey["id"] for journey in res.data["results"]}

        self.assertIn(journey_2.id, journeys)
        self.assertNotIn(journey_1.id, journeys)

    def test_filter_by_destination(self):
        journey_1 = sample_journey(
            route=sample_route(destination=sample_station(name="Kharkiv")),
        )
        journey_2 = sample_journey(
            route=sample_route(destination=sample_station(name="Odesa")),
        )

        res = self.client.get(JOURNEY_URL, {"destination": "odesa"})

        journeys = {journey["id"] for journey in res.data["results"]}

        self.assertIn(journey_2.id, journeys)
        self.assertNotIn(journey_1.id, journeys)

    def test_invalid_date_returns_400(self):
        res = self.client.get(JOURNEY_URL, {"date": "abc"})

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_retrieve_journey(self):
        journey = sample_journey()
        url = detail_url(journey.id)

        res = self.client.get(url)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["id"], journey.id)

    def test_create_journey_forbidden(self):
        route = sample_route()
        train = sample_train()

        payload = {
            "route": route.id,
            "train": train.id,
            "departure_time": "2026-12-10T09:00:00Z",
            "arrival_time": "2026-12-12T09:00:00Z",
            "crew": [],
        }

        res = self.client.post(JOURNEY_URL, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class AdminJourneyApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "admin@admin.com", "testpass", is_staff=True
        )
        self.client.force_authenticate(self.user)

    def test_create_journey(self):
        route = sample_route()
        train = sample_train()
        crew = Crew.objects.create(first_name="James", last_name="Bond")

        payload = {
            "route": route.id,
            "train": train.id,
            "departure_time": "2026-12-10T09:00:00Z",
            "arrival_time": "2026-12-12T09:00:00Z",
            "crew": [crew.id],
        }

        res = self.client.post(JOURNEY_URL, payload, format="json")

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Journey.objects.filter(id=res.data["id"]).exists())
