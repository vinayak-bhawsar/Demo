from services.rag.embedding_service import EmbeddingService
from services.rag.vector_service import VectorService


def main() -> None:
    # 1. Create services
    embedding_service = EmbeddingService()
    vector_service = VectorService()

    # 2. Make sure Qdrant collection exists
    vector_service.create_collection()

    # 3. Test document text
    text = "FastAPI is a Python framework for building APIs."

    # 4. Convert text into embedding
    vector = embedding_service.embed_query(text)

    print("Embedding dimensions:", len(vector))

    # 5. Metadata stored along with the vector
    payload = {
        "user_id": "test-user",
        "document_id": "test-document",
        "page": 1,
        "text": text,
    }

    # 6. Store vector in Qdrant
    vector_service.upsert_vectors(
        vectors=[vector],
        payloads=[payload],
    )

    print("Vector successfully stored in Qdrant.")

        # 7. Create a query
    query = "What is FastAPI?"

    # 8. Convert query into an embedding
    query_vector = embedding_service.embed_query(query)

    # 9. Search Qdrant
    results = vector_service.search(
        query_vector=query_vector,
        limit=5,
    )

    # 10. Display results
    print("\nSearch results:")

    for result in results:
        print("Score:", result.score)
        print("Payload:", result.payload)
        print("---")


if __name__ == "__main__":
    main()