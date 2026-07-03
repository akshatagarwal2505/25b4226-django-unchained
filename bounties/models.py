from django.conf import settings
from django.db import models


class Bounty(models.Model):
    """
    A single wanted poster on the bounty board.

    Every bounty belongs to exactly one user (the bounty-office clerk who
    filed it). The API layer is responsible for making sure a user can only
    ever see/edit/delete their own bounties - see bounties/views.py.
    """

    STATUS_WANTED = "wanted"
    STATUS_CAPTURED = "captured"
    STATUS_CHOICES = [
        (STATUS_WANTED, "Wanted"),
        (STATUS_CAPTURED, "Captured"),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bounties",
    )

    # Required fields - names below are non-negotiable per the assignment.
    target_name = models.CharField(max_length=255)
    reward = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_WANTED,
    )

    # A couple of extra "flavor" fields - optional per the brief, but nice
    # for a bit of Wild West color.
    location = models.CharField(max_length=255, blank=True, default="")
    danger_level = models.CharField(max_length=50, blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.target_name} ({self.status}) - owner: {self.owner.username}"
