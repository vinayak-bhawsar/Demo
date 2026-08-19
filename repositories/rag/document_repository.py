from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.document.document import Document


class DocumentRepository:
    """
    Repository responsible for database operations
    related to documents.
    """

    def __init__(self, db: Session) -> None:
        """
        Initialize the repository.

        Args:
            db: SQLAlchemy database session.
        """
        self.db = db

    # ----------------------------------------------------------------
    # Create
    # ----------------------------------------------------------------
    def create(self, document: Document) -> Document:
        """
        Add a new document to the current database session.

        The transaction is not committed here.
        The service layer controls the transaction.
        """

        self.db.add(document)
        self.db.flush()

        return document

    # ----------------------------------------------------------------
    # Get by ID
    # ----------------------------------------------------------------
    def get_by_id(self, document_id: UUID) -> Document | None:
        """
        Retrieve a document by its ID.
        """

        statement = select(Document).where(
            Document.id == document_id
        )

        return self.db.scalar(statement)

    # ----------------------------------------------------------------
    # Get user's document
    # ----------------------------------------------------------------
    def get_by_user(
        self,
        document_id: UUID,
        user_id: UUID,
    ) -> Document | None:
        """
        Retrieve a document only if it belongs to the given user.

        This prevents users from accessing another user's
        documents.
        """

        statement = select(Document).where(
            Document.id == document_id,
            Document.user_id == user_id,
        )

        return self.db.scalar(statement)

    # ----------------------------------------------------------------
    # Update
    # ----------------------------------------------------------------
    def update(self, document: Document) -> Document:
        """
        Flush changes made to a document.
        """

        self.db.flush()

        return document