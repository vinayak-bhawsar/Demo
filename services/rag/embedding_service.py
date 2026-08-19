from langchain_huggingface import HuggingFaceEmbeddings

from core.settings import settings


class EmbeddingService:
    """
    Service responsible for generating text embeddings
    using a Hugging Face Sentence Transformer model.
    """

    def __init__(self) -> None:
        """
        Initialize the embedding model.

        The model name is loaded from application settings
        so it can be changed through the environment without
        modifying the source code.
        """

        self.embeddings = HuggingFaceEmbeddings(
            model_name=settings.HF_EMBEDDING_MODEL,
        )

    def embed_query(self, text: str) -> list[float]:
        """
        Generate an embedding for a single query.

        Args:
            text: Text that needs to be converted into a vector.

        Returns:
            A list of floating-point values representing
            the semantic embedding of the text.
        """

        return self.embeddings.embed_query(text)

    def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """
        Generate embeddings for multiple documents.

        Args:
            texts: List of document chunks.

        Returns:
            List of embedding vectors.
        """

        return self.embeddings.embed_documents(texts)