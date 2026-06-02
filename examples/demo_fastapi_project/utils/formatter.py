"""Formatting helpers for demo API responses."""

from models.user import User


def format_user(user: User) -> dict:
    """Convert a User object into a JSON-like response dictionary."""
    return {
        "id": user.user_id,
        "display_name": user.name.upper(),
    }
