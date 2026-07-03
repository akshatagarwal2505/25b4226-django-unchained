from rest_framework import permissions


class IsOwner(permissions.BasePermission):
    """
    Object-level permission: only the bounty's owner may read/edit/delete it.

    This is defense-in-depth on top of the queryset filtering already done
    in BountyDetailView.get_queryset() (which scopes lookups to the
    requesting user's own bounties in the first place, so a stranger's
    bounty ID 404s instead of 403ing - see the comment there for why that
    matters for information leaks).
    """

    def has_object_permission(self, request, view, obj):
        return obj.owner_id == request.user.id
