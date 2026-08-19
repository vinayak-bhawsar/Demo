from pathlib import Path

from fastapi import UploadFile


class FileValidator:
    """
    Validates uploaded files before they enter the RAG pipeline.
    """

    MAX_FILE_SIZE = 10 * 1024 * 1024

    ALLOWED_EXTENSIONS = {
        "pdf",
        "txt",
        "docx",
    }

    ALLOWED_CONTENT_TYPES = {
        "pdf": "application/pdf",
        "txt": "text/plain",
        "docx": (
            "application/vnd.openxmlformats-officedocument"
            ".wordprocessingml.document"
        ),
    }

    @classmethod
    def validate(
        cls,
        file: UploadFile,
        file_size: int,
    ) -> tuple[str, str]:
        """
        Validate an uploaded file.

        Returns:
            tuple[str, str]:
                normalized filename and file extension.

        Raises:
            ValueError:
                If the file is invalid.
        """

        # ------------------------------------------------------------
        # 1. Validate filename
        # ------------------------------------------------------------

        filename = cls._validate_filename(
            file.filename
        )

        # ------------------------------------------------------------
        # 2. Extract extension
        # ------------------------------------------------------------

        extension = cls._get_extension(
            filename
        )

        # ------------------------------------------------------------
        # 3. Validate extension
        # ------------------------------------------------------------

        cls._validate_extension(
            extension
        )

        # ------------------------------------------------------------
        # 4. Validate MIME type
        # ------------------------------------------------------------

        cls._validate_content_type(
            extension,
            file.content_type,
        )

        # ------------------------------------------------------------
        # 5. Validate file size
        # ------------------------------------------------------------

        cls._validate_file_size(
            file_size
        )

        # ------------------------------------------------------------
        # 6. Return validated information
        # ------------------------------------------------------------

        return filename, extension

    @staticmethod
    def _validate_filename(
        filename: str | None,
    ) -> str:

        if not filename:
            raise ValueError(
                "Filename is required."
            )

        filename = Path(filename).name.strip()

        if not filename:
            raise ValueError(
                "Invalid filename."
            )

        return filename

    @staticmethod
    def _get_extension(
        filename: str,
    ) -> str:

        extension = (
            Path(filename)
            .suffix
            .lower()
            .lstrip(".")
        )

        if not extension:
            raise ValueError(
                "File type could not be determined."
            )

        return extension

    @classmethod
    def _validate_extension(
        cls,
        extension: str,
    ) -> None:

        if extension not in cls.ALLOWED_EXTENSIONS:
            raise ValueError(
                "Unsupported file type. "
                "Allowed types: PDF, TXT, DOCX."
            )

    @classmethod
    def _validate_content_type(
        cls,
        extension: str,
        content_type: str | None,
    ) -> None:

        if not content_type:
            raise ValueError(
                "File content type is required."
            )

        expected_content_type = (
            cls.ALLOWED_CONTENT_TYPES[extension]
        )

        if content_type != expected_content_type:
            raise ValueError(
                "File content type does not match "
                "the file extension."
            )

    @classmethod
    def _validate_file_size(
        cls,
        file_size: int,
    ) -> None:

        if file_size <= 0:
            raise ValueError(
                "Uploaded file is empty."
            )

        if file_size > cls.MAX_FILE_SIZE:
            raise ValueError(
                "File size exceeds the maximum allowed "
                "size of 10 MB."
            )