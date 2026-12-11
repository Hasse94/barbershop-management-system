"""Database connection: builds the SQLAlchemy engine from the DATABASE_URL setting."""

import os

from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine, text

# Read the .env file (if there is one) into environment variables.
# Real environments, like Render or GitHub Actions, set the variables directly instead.
load_dotenv()


def get_database_url() -> str:
    """Return the database URL from the environment.

    Raises:
        RuntimeError: If DATABASE_URL is not set.
    """
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Copy .env.example to .env and fill in your password."
        )
    return url


def create_db_engine(url: str | None = None) -> Engine:
    """Create the engine: SQLAlchemy's managed connection to the database.

    Args:
        url: A database URL. Leave it out to use DATABASE_URL from the environment.
    """
    return create_engine(url or get_database_url())


def check_connection() -> str:
    """Connect, ask PostgreSQL for its version, and return it. Proves the setup works."""
    engine = create_db_engine()
    with engine.connect() as connection:
        return connection.execute(text("SELECT version()")).scalar_one()


if __name__ == "__main__":
    # Runs only when started directly: python -m barbershop.database
    print(check_connection())
