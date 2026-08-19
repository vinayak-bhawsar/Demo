from uuid import UUID

from services.rag.document_processor import DocumentProcessor
from services.rag.embedding_service import EmbeddingService
from services.rag.vector_service import VectorService


class IngestionService:
    """
    Orchestrates the RAG document ingestion pipeline.

    Flow:
        File
        ↓
        DocumentProcessor
        ↓
        Chunks
        ↓
        EmbeddingService
        ↓
        Vectors
        ↓
        VectorService
        ↓
        Qdrant
    """

    def __init__(self) -> None:
        """
        Initialize all services required for ingestion.
        """

        self.document_processor = DocumentProcessor()
        self.embedding_service = EmbeddingService()
        self.vector_service = VectorService()

    def ingest_document(
        self,
        file_path: str,
        file_type: str,
        user_id: UUID,
        document_id: UUID,
        filename: str,
    ) -> int:
        """
        Process a document and store its embeddings in Qdrant.

        Args:
            file_path:
                Path of the uploaded file.

            file_type:
                Validated file type such as pdf or txt.

            user_id:
                ID of the authenticated user.

            document_id:
                ID of the document stored in PostgreSQL/Neon.

            filename:
                Original document filename.

        Returns:
            Number of chunks successfully stored.
        """

        # ------------------------------------------------------------
        # 1. Extract text and create chunks
        # ------------------------------------------------------------

        chunks = self.document_processor.process(
            file_path=file_path,
            file_type=file_type,
        )

        # ------------------------------------------------------------
        # 2. Extract plain text from LangChain Documents
        # ------------------------------------------------------------

        texts = [
            chunk.page_content
            for chunk in chunks
        ]

        # ------------------------------------------------------------
        # 3. Generate embeddings
        # ------------------------------------------------------------

        vectors = self.embedding_service.embed_documents(
            texts
        )

        # ------------------------------------------------------------
        # 4. Prepare Qdrant payloads
        # ------------------------------------------------------------

        payloads = []

        for chunk in chunks:
            payloads.append(
                {
                    "user_id": str(user_id),
                    "document_id": str(document_id),
                    "filename": filename,
                    "text": chunk.page_content,
                    "page": chunk.metadata.get("page"),
                }
            )

        # ------------------------------------------------------------
        # 5. Store vectors in Qdrant
        # ------------------------------------------------------------

        self.vector_service.upsert_vectors(
            vectors=vectors,
            payloads=payloads,
        )

        # ------------------------------------------------------------
        # 6. Return number of processed chunks
        # ------------------------------------------------------------

        return len(chunks)