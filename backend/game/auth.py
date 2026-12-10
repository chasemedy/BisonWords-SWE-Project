"""Firebase Authentication for the API (FR1).

The React app signs the user in with Firebase and sends the ID token as
`Authorization: Bearer <token>`. We verify it with the Firebase Admin SDK and
map the Firebase uid to a Django user, creating one on first sign-in.

For local development without a Firebase project, set ALLOW_DEV_AUTH (on by
default when DEBUG is on and FIREBASE_CREDENTIALS is unset) and send
`Authorization: Dev <display name>` instead.
"""
import logging
import re

from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import authentication, exceptions

from .models import Profile

logger = logging.getLogger(__name__)
_firebase_app = None


def _firebase():
    global _firebase_app
    if _firebase_app is None:
        import firebase_admin
        from firebase_admin import credentials

        if not settings.FIREBASE_CREDENTIALS:
            raise exceptions.AuthenticationFailed("Firebase is not configured on the server.")
        _firebase_app = firebase_admin.initialize_app(
            credentials.Certificate(settings.FIREBASE_CREDENTIALS)
        )
    return _firebase_app


def user_from_claims(uid, name=None, email="", picture=""):
    User = get_user_model()
    user, created = User.objects.get_or_create(username=uid[:150])
    profile = getattr(user, "profile", None) if not created else None
    if profile is None:
        fallback = (email.split("@")[0] if email else "") or "Player"
        Profile.objects.create(
            user=user,
            display_name=(name or fallback)[:40],
            email=email or "",
            photo_url=picture or "",
        )
    return user


def user_from_token(raw_header):
    """Turn an Authorization header value into a user, or raise."""
    if not raw_header:
        return None
    scheme, _, credential = raw_header.partition(" ")
    credential = credential.strip()
    scheme = scheme.lower()

    if scheme == "bearer" and credential:
        from firebase_admin import auth as fb_auth

        try:
            claims = fb_auth.verify_id_token(credential, app=_firebase())
        except exceptions.AuthenticationFailed:
            raise
        except Exception as exc:
            logger.info("Rejected Firebase token: %s", exc)
            raise exceptions.AuthenticationFailed("Invalid or expired sign-in token.")
        return user_from_claims(
            claims["uid"], claims.get("name"), claims.get("email", ""), claims.get("picture", "")
        )

    if scheme == "dev" and settings.ALLOW_DEV_AUTH:
        name = credential[:40].strip()
        if not name:
            raise exceptions.AuthenticationFailed("Dev sign-in needs a name.")
        uid = "dev-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        return user_from_claims(uid, name)

    raise exceptions.AuthenticationFailed("Unsupported authorization header.")


class FirebaseAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        user = user_from_token(header)
        if user is None:
            return None
        return (user, None)

    def authenticate_header(self, request):
        return "Bearer"
