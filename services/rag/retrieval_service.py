from uuid import UUID

from services.rag.embedding_service import EmbeddingService
from services.rag.vector_service import VectorService


class RetrievalService:
    """
    Responsible for retrieving relevant document chunks
    from the vector database.
    """

    def __init__(self) -> None:
        self.embedding_service = EmbeddingService()
        self.vector_service = VectorService()

    def retrieve(
        self,
        question: str,
        user_id: UUID,
        limit: int = 5,
    ):
        """
        Retrieve relevant chunks for a user's question.
        """

        if not question.strip():
            raise ValueError(
                "Question cannot be empty."
            )

        # 1. Convert question → embedding
        query_vector = (
            self.embedding_service.embed_query(
                question
            )
        )

        # 2. Search Qdrant
        results = self.vector_service.search(
            query_vector=query_vector,
            limit=limit,
            user_id=user_id,
        )

        return results