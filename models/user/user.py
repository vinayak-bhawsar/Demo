import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class User(Base):
    """
    SQLAlchemy model representing an application user.
    """

    __tablename__ = "users"

    # ----------------------------------------------------------------
    # Primary Key
    # ----------------------------------------------------------------
    # UUID provides a globally unique identifier for each user.
    # uuid4() generates the ID on the application side.
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # ----------------------------------------------------------------
    # User Information
    # ----------------------------------------------------------------
    # User's display/full name.
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # ----------------------------------------------------------------
    # Authentication
    # ----------------------------------------------------------------
    # Email is used as the unique login identifier.
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    # Store only the securely hashed password.
    # Never store the plain-text password.
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # ----------------------------------------------------------------
    # Account Status
    # ----------------------------------------------------------------
    # Allows an account to be disabled without deleting the user.
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        server_default="true",
        nullable=False,
    )

    # ----------------------------------------------------------------
    # Timestamps
    # ----------------------------------------------------------------
    # PostgreSQL automatically records when the user is created.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # PostgreSQL updates this value whenever the row is modified.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )