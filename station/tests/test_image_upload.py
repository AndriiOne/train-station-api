import tempfile

from PIL import Image
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from rest_framework.test import APIClient
from rest_framework import status

from station.tests.helpers import sample_station, sample_train

STATION_URL = reverse("station:station-list")


def station_image_url(station_id):
    return reverse("station:station-upload-image", args=[station_id])


def train_image_url(train_id):
    return reverse("station:train-upload-image", args=[train_id])


def create_temp_image():
    image_file = tempfile.NamedTemporaryFile(suffix=".jpg")
    Image.new("RGB", (10, 10)).save(image_file, format="JPEG")
    image_file.seek(0)
    return image_file


class StationImageUploadTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = get_user_model().objects.create_user(
            "admin@test.com", "testpass", is_staff=True
        )
        self.client.force_authenticate(self.admin)
        self.station = sample_station()

    def tearDown(self):
        self.station.refresh_from_db()
        self.station.image.delete()

    def test_upload_image_to_station(self):
        with create_temp_image() as image_file:
            res = self.client.post(
                station_image_url(self.station.id),
                {"image": image_file},
                format="multipart",
            )
            self.station.refresh_from_db()

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("image", res.data)
        self.assertTrue(self.station.image)

    def test_upload_not_image_returns_400(self):
        res = self.client.post(
            station_image_url(self.station.id),
            {"image": "not image"},
            format="multipart",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_image_url_shown_in_station_list(self):
        with create_temp_image() as image_file:
            res = self.client.post(
                station_image_url(self.station.id),
                {"image": image_file},
                format="multipart",
            )

            self.station.refresh_from_db()

        res = self.client.get(STATION_URL)

        for station in res.data["results"]:
            if station["id"] == self.station.id:
                self.assertIsNotNone(station["image"])

    def test_upload_image_forbidden_for_regular_user(self):
        user = get_user_model().objects.create_user(
            "user@test.com", "testpass"
        )
        self.client.force_authenticate(user)

        with create_temp_image() as image_file:
            res = self.client.post(
                station_image_url(self.station.id),
                {"image": image_file},
                format="multipart",
            )

        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class TrainImageUploadTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = get_user_model().objects.create_user(
            "admin@test.com", "testpass", is_staff=True
        )
        self.client.force_authenticate(self.admin)
        self.train = sample_train()

    def tearDown(self):
        self.train.refresh_from_db()
        self.train.image.delete()

    def test_upload_image_to_train(self):
        with create_temp_image() as image_file:
            res = self.client.post(
                train_image_url(self.train.id),
                {"image": image_file},
                format="multipart",
            )

            self.train.refresh_from_db()

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("image", res.data)
        self.assertTrue(self.train.image)

    def test_upload_image_forbidden_for_regular_user(self):
        user = get_user_model().objects.create_user(
            "user@test.com", "testpass"
        )
        self.client.force_authenticate(user)

        with create_temp_image() as image_file:
            res = self.client.post(
                train_image_url(self.train.id),
                {"image": image_file},
                format="multipart",
            )

        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
