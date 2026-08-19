from services.rag.chat_model_service import ChatModelService


def main() -> None:
    chat_service = ChatModelService()

    response = chat_service.generate(
        "Explain FastAPI in one simple sentence."
    )

    print("\nGroq response:")
    print(response)


if __name__ == "__main__":
    main()