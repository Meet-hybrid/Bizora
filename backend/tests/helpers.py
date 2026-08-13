"""Shared test helpers (plain functions, importable by any test module).

Kept out of conftest so tests can import them directly — conftest is for
fixtures, helpers.py is for functions.
"""

from application.services.auth import create_access_token


def auth_headers_for(user) -> dict:
    """Authorization header carrying a VALID token for a user.

    Signed with the test SECRET_KEY from conftest — the same key the
    get_current_user dependency verifies against, so the token is
    accepted for as long as it's unexpired.
    """
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}
