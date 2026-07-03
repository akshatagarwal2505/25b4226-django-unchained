from django.core.cache import cache
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import Bounty
from .permissions import IsOwner
from .serializers import BountySerializer, RegisterSerializer


def _bounty_list_cache_key(user_id):
    """One cache entry per user, so we never accidentally serve one user's
    bounty list to another user out of the cache."""
    return f"bounty_list:user:{user_id}"


# --------------------------------------------------------------------------
# Auth views
# --------------------------------------------------------------------------

class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/ - create a new user."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    # Tighter throttle than the general "user" rate - registration spam /
    # username-enumeration attempts should get slowed down hard.
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class ThrottledTokenObtainPairView(TokenObtainPairView):
    """POST /api/auth/login/ - returns an access/refresh token pair.

    Wrapped only to attach a tight throttle scope, so repeated wrong-
    password guesses against a username get slowed down (brute-force /
    credential-stuffing defense).
    """

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class ThrottledTokenRefreshView(TokenRefreshView):
    """POST /api/auth/refresh/ - exchanges a refresh token for a new access token."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


# --------------------------------------------------------------------------
# Bounty views
# --------------------------------------------------------------------------

class BountyListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/bounties/  - list only the requesting user's bounties.
    POST /api/bounties/  - create a bounty owned by the requesting user.

    The list endpoint is cached per-user (see settings.CACHES - LocMemCache,
    no extra services required) and the cache is explicitly cleared any
    time this user's bounties change (create here; update/delete in
    BountyDetailView below), so it never serves stale data after a write.
    """

    serializer_class = BountySerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [UserRateThrottle]

    def get_queryset(self):
        return Bounty.objects.filter(owner=self.request.user)

    def list(self, request, *args, **kwargs):
        cache_key = _bounty_list_cache_key(request.user.id)
        cached_data = cache.get(cache_key)
        if cached_data is not None:
            return Response(cached_data)

        response = super().list(request, *args, **kwargs)
        cache.set(cache_key, response.data, timeout=60)
        return response

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
        cache.delete(_bounty_list_cache_key(self.request.user.id))


class BountyDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET             /api/bounties/<id>/  - retrieve a single bounty.
    PUT/PATCH       /api/bounties/<id>/  - update a single bounty.
    DELETE          /api/bounties/<id>/  - delete a single bounty.

    All three require auth + ownership. Ownership is enforced twice, on
    purpose:

    1. get_queryset() only ever looks inside the requesting user's own
       bounties. This means requesting someone else's bounty ID returns a
       plain 404, not a 403 - so a client can't tell the difference between
       "that ID doesn't exist" and "that ID belongs to someone else". That
       distinction matters: leaking "yes, ID 42 exists, you just can't see
       it" is itself a small information leak (it confirms IDs / activity
       levels to an attacker probing sequential IDs).
    2. IsOwner is kept as a second, independent check (defense-in-depth) in
       case get_queryset is ever changed later and accidentally loosened.
    """

    serializer_class = BountySerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    throttle_classes = [UserRateThrottle]

    def get_queryset(self):
        return Bounty.objects.filter(owner=self.request.user)

    def perform_update(self, serializer):
        serializer.save()
        cache.delete(_bounty_list_cache_key(self.request.user.id))

    def perform_destroy(self, instance):
        owner_id = instance.owner_id
        instance.delete()
        cache.delete(_bounty_list_cache_key(owner_id))
