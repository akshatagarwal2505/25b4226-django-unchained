from django.contrib import admin
from django.urls import path, include

from bounties.views import (
    RegisterView,
    ThrottledTokenObtainPairView,
    ThrottledTokenRefreshView,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    # Auth endpoints - required paths from the assignment brief.
    path("api/auth/register/", RegisterView.as_view(), name="auth-register"),
    path("api/auth/login/", ThrottledTokenObtainPairView.as_view(), name="auth-login"),
    path("api/auth/refresh/", ThrottledTokenRefreshView.as_view(), name="auth-refresh"),
    # Bounty CRUD endpoints, defined in the bounties app.
    path("api/", include("bounties.urls")),
]
