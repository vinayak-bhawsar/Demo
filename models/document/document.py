import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Document(Base):
    """
    SQLAlchemy model representing an uploaded document.

    The document record stores application-level metadata
    about a user's uploaded file.

    The actual document chunks and embeddings are stored
    separately in Qdrant.
    """

    __tablename__ = "documents"

    # ----------------------------------------------------------------
    # Primary Key
    # ----------------------------------------------------------------
    # UUID provides a globally unique identifier for each document.
    # The ID is generated on the application side.
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # ----------------------------------------------------------------
    # Owner
    # ----------------------------------------------------------------
    # Identifies the user who uploaded the document.
    #
    # We will use this ID later to ensure that a user can only
    # retrieve/search their own documents.
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )

    # ----------------------------------------------------------------
    # File Information
    # ----------------------------------------------------------------
    # Original name of the uploaded file.
    filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # File type/extension, for example:
    # "pdf", "txt", "docx"
    file_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    # Size of the uploaded file in bytes.
    file_size: Mapped[int] = mapped_column(
        nullable=False,
    )

    # ----------------------------------------------------------------
    # Processing Status
    # ----------------------------------------------------------------
    # Tracks the document ingestion pipeline.
    #
    # Example:
    # uploaded → processing → completed
    #
    # If something fails:
    # processing → failed
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="uploaded",
        index=True,
    )

    # ----------------------------------------------------------------
    # Timestamps
    # ----------------------------------------------------------------
    # PostgreSQL records when the document was created.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # PostgreSQL updates this value when the document changes.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )