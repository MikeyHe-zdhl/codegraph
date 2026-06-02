"""Demo FastAPI-style application entry.

This sample does not require FastAPI to be installed. It only mimics
the import structure of a small API project for CodeGraph AI demos.
"""

from api.user_routes import list_users_route


def run_app() -> list[dict]:
    """Run the demo application flow."""
    return list_users_route()


if __name__ == "__main__":
    print(run_app())
