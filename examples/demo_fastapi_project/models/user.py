"""Demo user model."""

from dataclasses import dataclass


@dataclass
class User:
    """Simple user data model."""

    user_id: int
    name: str
