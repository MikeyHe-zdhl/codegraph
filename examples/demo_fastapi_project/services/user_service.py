"""Demo user service layer."""

from models.user import User
from utils.formatter import format_user


class UserService:
    """Service that prepares user data for API routes."""

    def list_users(self) -> list[dict]:
        """Return formatted demo users."""
        users = [
            User(user_id=1, name="Ada"),
            User(user_id=2, name="Linus"),
        ]
        return [format_user(user) for user in users]

    def get_user(self, user_id: int) -> dict | None:
        """Return a single formatted demo user."""
        for user in self.list_users():
            if user["id"] == user_id:
                return user
        return None
