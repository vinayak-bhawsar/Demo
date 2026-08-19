from uuid import uuid4

from services.rag.ingestion_service import IngestionService


def main() -> None:
    ingestion_service = IngestionService()

    chunks_count = ingestion_service.ingest_document(
        file_path="test/sample.pdf",
        file_type="pdf",
        user_id=uuid4(),
        document_id=uuid4(),
        filename="sample.pdf",
    )

    print(
        f"Successfully ingested {chunks_count} chunks."
    )


if __name__ == "__main__":
    main()