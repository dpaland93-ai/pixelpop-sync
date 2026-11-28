import requests

from . import config


class LoginError(Exception):
    """Raised when Photolab rejects the email/password."""


def login(email: str, password: str) -> str:
    """Log in to Photolab and return a fresh bearer token.

    Mirrors Dashboard V2's own login call (POST /api/v1/auth/login), so the token
    we get back is the same kind the dashboard uses, with the same expiry.
    """
    response = requests.post(
        config.PHOTOLAB_AUTH_URL,
        json={"email": email.lower(), "password": password},
        timeout=30,
    )

    if response.status_code in (401, 403):
        raise LoginError(f"Photolab rejected the login (HTTP {response.status_code})")

    response.raise_for_status()
    token = response.json()["data"]["token"]

    if not token:
        raise LoginError("Login response did not include a token")

    return token
