from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.user.user import User


class UserRepository:
    """
    Repository responsible for database operations related to users.
    """

    def __init__(self, db: Session):
        """
        Initialize the repository with a database session.

        Args:
            db: SQLAlchemy database session.
        """

        self.db = db

    # ----------------------------------------------------------------
    # Find User By Email
    # ----------------------------------------------------------------
    def get_by_email(self, email: str) -> User | None:
        """
        Find a user by their email address.

        Args:
            email: User's email address.

        Returns:
            User object if found, otherwise None.
        """

        statement = select(User).where(User.email == email)

        return self.db.scalar(statement)

    # ----------------------------------------------------------------
    # Find User By ID
    # ----------------------------------------------------------------
    def get_by_id(self, user_id: UUID) -> User | None:
        """
        Find a user by their UUID.

        Args:
            user_id: User's UUID.

        Returns:
            User object if found, otherwise None.
        """

        statement = select(User).where(User.id == user_id)

        return self.db.scalar(statement)

    # ----------------------------------------------------------------
    # Create User
    # ----------------------------------------------------------------
    def create(self, user: User) -> User:
        """
        Add a new user to the current database transaction.

        Args:
            user: SQLAlchemy User object.

        Returns:
            The created User object.
        """

        self.db.add(user)
        self.db.flush()
        self.db.refresh(user)

        return user