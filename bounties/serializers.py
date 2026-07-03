from django.contrib.auth import password_validation
from django.contrib.auth.models import User
from rest_framework import serializers

from .models import Bounty


class RegisterSerializer(serializers.ModelSerializer):
    """
    Handles POST /api/auth/register/

    Deliberately does NOT return the password (write_only) and runs the
    password through Django's built-in validators (min length, not too
    common, not entirely numeric, not too similar to the username) instead
    of trusting whatever the client sends.
    """

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]
        extra_kwargs = {"email": {"required": False}}

    def validate_username(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Username can't be blank.")
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("That username is already taken, partner.")
        return value

    def validate_password(self, value):
        # Runs Django's configured AUTH_PASSWORD_VALIDATORS against the
        # raw password (common-password check, min length, etc.).
        password_validation.validate_password(value)
        return value

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=validated_data["password"],
        )


class BountySerializer(serializers.ModelSerializer):
    """
    Handles the /api/bounties/ list+create and /api/bounties/<id>/ detail
    endpoints. `owner` is always derived from the authenticated request,
    never from client input - see BountyListCreateView.perform_create.
    """

    owner = serializers.ReadOnlyField(source="owner.username")

    # Declared explicitly (rather than left to the default ModelSerializer
    # mapping) so we can force coerce_to_string=False - without this, DRF
    # would serialize the reward as a JSON string instead of a number.
    reward = serializers.DecimalField(
        max_digits=12, decimal_places=2, coerce_to_string=False
    )

    class Meta:
        model = Bounty
        fields = [
            "id",
            "target_name",
            "reward",
            "status",
            "location",
            "danger_level",
            "owner",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "owner", "created_at", "updated_at"]

    def validate_target_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("target_name can't be blank.")
        if len(value) > 255:
            raise serializers.ValidationError("target_name is too long (max 255 characters).")
        return value

    def validate_reward(self, value):
        if value < 0:
            raise serializers.ValidationError("reward can't be negative - even outlaws have limits.")
        if value > 99_999_999.99:
            raise serializers.ValidationError("reward is unreasonably large.")
        return value

    def validate_status(self, value):
        valid = {choice[0] for choice in Bounty.STATUS_CHOICES}
        if value not in valid:
            raise serializers.ValidationError(f"status must be one of {sorted(valid)}.")
        return value
