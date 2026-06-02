"""Demo user route handlers."""

from services.user_service import UserService


def list_users_route() -> list[dict]:
    """Return formatted users for an API route."""
    service = UserService()
    return service.list_users()
