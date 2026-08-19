from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
)

from models.conversation.message import Message


class HistoryService:
    """
    Converts database conversation messages
    into LangChain message objects.
    """

    @staticmethod
    def to_langchain_messages(
        messages: list[Message],
    ) -> list[BaseMessage]:
        """
        Convert database messages into LangChain messages.
        """

        history: list[BaseMessage] = []

        for message in messages:

            if message.role == "user":
                history.append(
                    HumanMessage(
                        content=message.content,
                    )
                )

            elif message.role == "assistant":
                history.append(
                    AIMessage(
                        content=message.content,
                    )
                )

        return history