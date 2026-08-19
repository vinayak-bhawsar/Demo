from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.orm import Session

from models.document.document import Document
from repositories.rag.document_repository import DocumentRepository
from utils.file_validator import FileValidator


class UploadService:
    """
    Service responsible for document upload business logic.

    Responsibilities:
    - Validate the uploaded file.
    - Create the document metadata record.
    - Delegate database operations to the repository.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.document_repository = DocumentRepository(db)

    def create_document_record(
        self,
        file: UploadFile,
        user_id: UUID,
        file_size: int,
    ) -> Document:
        """
        Validate the uploaded file and create its
        database record.
        """

        # ------------------------------------------------------------
        # Validate file and get normalized information
        # ------------------------------------------------------------

        filename, file_type = FileValidator.validate(
            file=file,
            file_size=file_size,
        )

        # ------------------------------------------------------------
        # Create database object
        # ------------------------------------------------------------

        document = Document(
            user_id=user_id,
            filename=filename,
            file_type=file_type,
            file_size=file_size,
            status="uploaded",
        )

        # ------------------------------------------------------------
        # Save through repository
        # ------------------------------------------------------------

        return self.document_repository.create(
            document
        )