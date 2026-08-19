from uuid import UUID, uuid4

from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PayloadSchemaType,
    PointStruct,
    VectorParams,
)

from app.logger import logger
from core.qdrant import qdrant_client


class VectorService:
    """
    Service responsible for storing and searching
    document embeddings in Qdrant.
    """

    COLLECTION_NAME = "rag_documents"

    # Must match the dimension of the Hugging Face
    # embedding model being used.
    VECTOR_SIZE = 384

    def __init__(self) -> None:
        """
        Initialize the vector service.

        The collection and required payload indexes
        are ensured when the service is initialized.
        """

        self.client = qdrant_client

        # Make sure the Qdrant collection exists.
        self.create_collection()

    # ----------------------------------------------------------------
    # Collection
    # ----------------------------------------------------------------

    def create_collection(self) -> None:
        """
        Create the Qdrant collection if it does not exist.

        If the collection already exists, it is not recreated.

        Payload indexes are ensured in both cases.
        """

        collections = self.client.get_collections()

        collection_exists = any(
            collection.name == self.COLLECTION_NAME
            for collection in collections.collections
        )

        if collection_exists:
            logger.info(
                "Qdrant collection '%s' already exists.",
                self.COLLECTION_NAME,
            )

        else:
            self.client.create_collection(
                collection_name=self.COLLECTION_NAME,
                vectors_config=VectorParams(
                    size=self.VECTOR_SIZE,
                    distance=Distance.COSINE,
                ),
            )

            logger.info(
                "Qdrant collection '%s' created.",
                self.COLLECTION_NAME,
            )

        # IMPORTANT:
        # This must run even when the collection already exists.
        self.ensure_payload_indexes()

    # ----------------------------------------------------------------
    # Payload Indexes
    # ----------------------------------------------------------------

    def ensure_payload_indexes(self) -> None:
        """
        Ensure payload fields used for filtering
        have Qdrant indexes.

        These indexes are required for efficient
        filtering during similarity search.
        """

        self.client.create_payload_index(
            collection_name=self.COLLECTION_NAME,
            field_name="user_id",
            field_schema=PayloadSchemaType.KEYWORD,
        )

        self.client.create_payload_index(
            collection_name=self.COLLECTION_NAME,
            field_name="document_id",
            field_schema=PayloadSchemaType.KEYWORD,
        )

        logger.info(
            "Qdrant payload indexes ensured successfully."
        )

    # ----------------------------------------------------------------
    # Store Vectors
    # ----------------------------------------------------------------

    def upsert_vectors(
        self,
        vectors: list[list[float]],
        payloads: list[dict],
    ) -> None:
        """
        Store document vectors and their metadata in Qdrant.

        Args:
            vectors:
                Generated embedding vectors.

            payloads:
                Metadata associated with each vector.

        Raises:
            ValueError:
                If vectors and payloads do not match
                or no vectors are provided.
        """

        if len(vectors) != len(payloads):
            raise ValueError(
                "Number of vectors must match "
                "number of payloads."
            )

        points: list[PointStruct] = []

        for vector, payload in zip(
            vectors,
            payloads,
        ):
            points.append(
                PointStruct(
                    id=str(uuid4()),
                    vector=vector,
                    payload=payload,
                )
            )

        if not points:
            raise ValueError(
                "No vectors provided for insertion."
            )

        self.client.upsert(
            collection_name=self.COLLECTION_NAME,
            points=points,
        )

        logger.info(
            "Successfully stored %d vectors in Qdrant.",
            len(points),
        )

    # ----------------------------------------------------------------
    # Search
    # ----------------------------------------------------------------

    def search(
        self,
        query_vector: list[float],
        limit: int = 5,
        user_id: UUID | None = None,
    ):
        """
        Search Qdrant for semantically similar chunks.

        If user_id is provided, only vectors belonging
        to that user are searched.

        Args:
            query_vector:
                Embedding vector generated from the user's question.

            limit:
                Maximum number of results to return.

            user_id:
                Authenticated user's UUID.

        Returns:
            List of Qdrant search results.
        """

        # ------------------------------------------------------------
        # Validate limit
        # ------------------------------------------------------------

        if limit <= 0:
            raise ValueError(
                "Search limit must be greater than zero."
            )

        # ------------------------------------------------------------
        # Build user filter
        # ------------------------------------------------------------

        query_filter = None

        if user_id is not None:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="user_id",
                        match=MatchValue(
                            value=str(user_id),
                        ),
                    )
                ]
            )

        # ------------------------------------------------------------
        # Search Qdrant
        # ------------------------------------------------------------

        results = self.client.query_points(
            collection_name=self.COLLECTION_NAME,
            query=query_vector,
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
        )

        logger.info(
            "Qdrant search completed. "
            "Results: %d, user_id: %s",
            len(results.points),
            user_id,
        )

        for result in results.points:
            logger.info(
                "Qdrant result - score: %.4f, filename: %s, page: %s",
                result.score,
                result.payload.get("filename")
                if result.payload
                else None,
                result.payload.get("page")
                if result.payload
                else None,
            )

        return results.points