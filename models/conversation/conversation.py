import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base


class Conversation(Base):
    """
    Stores a chat conversation belonging to a user.
    """

    __tablename__ = "conversations"

    # ---------------------------------------------------------------
    # Conversation ID
    # ---------------------------------------------------------------

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # ---------------------------------------------------------------
    # User ID
    # ---------------------------------------------------------------

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    # ---------------------------------------------------------------
    # Conversation Title
    # ---------------------------------------------------------------

    title: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # ---------------------------------------------------------------
    # Conversation Summary
    # ---------------------------------------------------------------

    summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # ---------------------------------------------------------------
    # Created At
    # ---------------------------------------------------------------

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # ---------------------------------------------------------------
    # Updated At
    # ---------------------------------------------------------------

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # ---------------------------------------------------------------
    # Messages Relationship
    # ---------------------------------------------------------------

    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
    )