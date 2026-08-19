from services.rag.embedding_service import EmbeddingService


embedding_service = EmbeddingService()

vector = embedding_service.embed_query(
    "What is FastAPI?"
)

print("Vector dimensions:", len(vector))
print("First 5 values:", vector[:5])