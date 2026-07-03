import logging

from rest_framework.response import Response
from rest_framework.views import exception_handler
from rest_framework import status as http_status

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Wraps DRF's default exception handler.

    DRF already turns most expected errors (validation errors, 404s, auth
    failures, throttling) into clean JSON. This handler only kicks in for
    the *unexpected* case - a bug raising a raw Python exception - so we
    return a generic message instead of letting Django's error machinery
    (or, worse, DEBUG=True) leak a stack trace / file paths / settings to
    the client.
    """
    response = exception_handler(exc, context)

    if response is None:
        logger.exception("Unhandled exception in API view", exc_info=exc)
        return Response(
            {"detail": "Something went wrong on our end, partner. Try again shortly."},
            status=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return response
