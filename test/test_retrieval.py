from uuid import UUID

from services.rag.retrieval_service import RetrievalService


def main() -> None:
    retrieval_service = RetrievalService()

    results = retrieval_service.retrieve(
        question="What is FastAPI?",
        user_id=UUID(
            "fdd794bf-2906-4fcc-afe0-15b55402fc39"
        ),
        limit=5,
    )

    print("\nRetrieved chunks:")

    for result in results:
        print("Score:", result.score)
        print("Payload:", result.payload)
        print("--------------------------------")


if __name__ == "__main__":
    main()