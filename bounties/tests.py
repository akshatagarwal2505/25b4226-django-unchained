# Quick manual sanity checks live in this file. Feel free to expand these -
# a few starter cases are included so `python manage.py test` has something
# to run out of the box.

from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Bounty


class BountyOwnershipTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username="alice", password="wranglerpass123")
        self.bob = User.objects.create_user(username="bob", password="wranglerpass456")

        self.alice_bounty = Bounty.objects.create(
            owner=self.alice, target_name="Billy the Kid", reward=500, status="wanted"
        )

    def _login(self, username, password):
        url = reverse("auth-login")
        response = self.client.post(url, {"username": username, "password": password})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data["access"]

    def test_owner_can_view_own_bounty(self):
        token = self._login("alice", "wranglerpass123")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        url = reverse("bounty-detail", args=[self.alice_bounty.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_other_user_cannot_view_bounty(self):
        token = self._login("bob", "wranglerpass456")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        url = reverse("bounty-detail", args=[self.alice_bounty.id])
        response = self.client.get(url)
        # Should look like it doesn't exist, not like it's forbidden.
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_anonymous_cannot_list_bounties(self):
        url = reverse("bounty-list-create")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
