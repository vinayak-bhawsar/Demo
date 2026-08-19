from uuid import UUID

from sqlalchemy.orm import Session

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
)

from models.conversation.conversation import Conversation
from models.conversation.message import Message

from repositories.conversation.conversation_repository import (
    ConversationRepository,
)

from repositories.conversation.message_repository import (
    MessageRepository,
)


class ConversationService:
    """
    Handles conversation and message business logic.

    Responsibilities:
    - Create conversations
    - Get conversations
    - Validate conversation ownership
    - Save messages
    - Get recent messages
    - Get complete conversation history
    - Convert database history into LangChain messages
    - Update conversation summaries
    """

    def __init__(
        self,
        db: Session,
    ) -> None:
        """
        Initialize the conversation service.
        """

        self.conversation_repository = (
            ConversationRepository(db)
        )

        self.message_repository = (
            MessageRepository(db)
        )

    # ===============================================================
    # CREATE CONVERSATION
    # ===============================================================

    def create_conversation(
        self,
        user_id: UUID,
        title: str | None = None,
    ) -> Conversation:
        """
        Create a new conversation for a user.
        """

        conversation = Conversation(
            user_id=user_id,
            title=title,
        )

        return self.conversation_repository.create(
            conversation
        )

    # ===============================================================
    # CREATE ALIAS
    # ===============================================================

    def create(
        self,
        user_id: UUID,
        title: str | None = None,
    ) -> Conversation:
        """
        Create a new conversation.

        Alias used by the chat route.
        """

        return self.create_conversation(
            user_id=user_id,
            title=title,
        )

    # ===============================================================
    # GET USER CONVERSATION
    # ===============================================================

    def get_user_conversation(
        self,
        conversation_id: UUID,
        user_id: UUID,
    ) -> Conversation:
        """
        Get a conversation only if it belongs
        to the authenticated user.
        """

        conversation = (
            self.conversation_repository.get_by_id(
                conversation_id
            )
        )

        if conversation is None:
            raise ValueError(
                "Conversation not found."
            )

        if conversation.user_id != user_id:
            raise ValueError(
                "You do not have access to this conversation."
            )

        return conversation

    # ===============================================================
    # GET CONVERSATION ALIAS
    # ===============================================================

    def get(
        self,
        conversation_id: UUID,
        user_id: UUID,
    ) -> Conversation | None:
        """
        Get a conversation belonging to the authenticated user.

        Returns:
            Conversation if found and owned by the user.
            None otherwise.
        """

        try:
            return self.get_user_conversation(
                conversation_id=conversation_id,
                user_id=user_id,
            )

        except ValueError:
            return None

    # ===============================================================
    # ADD MESSAGE
    # ===============================================================

    def add_message(
        self,
        conversation_id: UUID,
        role: str,
        content: str,
    ) -> Message:
        """
        Save a user or assistant message.
        """

        if role not in {
            "user",
            "assistant",
        }:
            raise ValueError(
                "Invalid message role."
            )

        content = content.strip()

        if not content:
            raise ValueError(
                "Message content cannot be empty."
            )

        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
        )

        return self.message_repository.create(
            message
        )

    # ===============================================================
    # GET RECENT MESSAGES
    # ===============================================================

    def get_recent_messages(
        self,
        conversation_id: UUID,
        limit: int = 10,
    ) -> list[Message]:
        """
        Get the most recent messages from a conversation.

        IMPORTANT:
        Messages belong to MessageRepository.

        Therefore this method MUST use:

            self.message_repository

        and NOT:

            self.conversation_repository
        """

        if limit <= 0:
            raise ValueError(
                "Message limit must be greater than zero."
            )

        return (
            self.message_repository
            .get_recent_messages(
                conversation_id=conversation_id,
                limit=limit,
            )
        )

    # ===============================================================
    # GET FULL HISTORY
    # ===============================================================

    def get_history(
        self,
        conversation_id: UUID,
    ) -> list[Message]:
        """
        Get the complete conversation history.

        Messages are returned in chronological order.
        """

        return (
            self.message_repository
            .get_by_conversation(
                conversation_id
            )
        )

    # ===============================================================
    # GET HISTORY AS LANGCHAIN MESSAGES
    # ===============================================================

    def get_history_messages(
        self,
        conversation_id: UUID,
        limit: int = 10,
    ) -> list[BaseMessage]:
        """
        Get recent conversation history and convert
        database messages into LangChain messages.

        Database role:
            user
                -> HumanMessage

            assistant
                -> AIMessage

        Example:

            Database:
                user: What is FastAPI?
                assistant: FastAPI is a Python framework.

            LangChain:
                HumanMessage(...)
                AIMessage(...)
        """

        # -----------------------------------------------------------
        # Validate limit
        # -----------------------------------------------------------

        if limit <= 0:
            raise ValueError(
                "History limit must be greater than zero."
            )

        # -----------------------------------------------------------
        # Get recent messages from database
        # -----------------------------------------------------------

        messages = self.get_recent_messages(
            conversation_id=conversation_id,
            limit=limit,
        )

        # -----------------------------------------------------------
        # Convert database messages into LangChain messages
        # -----------------------------------------------------------

        history: list[BaseMessage] = []

        for message in messages:

            if message.role == "user":

                history.append(
                    HumanMessage(
                        content=message.content
                    )
                )

            elif message.role == "assistant":

                history.append(
                    AIMessage(
                        content=message.content
                    )
                )

        return history

    # ===============================================================
    # UPDATE SUMMARY
    # ===============================================================

    def update_summary(
        self,
        conversation: Conversation,
        summary: str,
    ) -> Conversation:
        """
        Update the long-term conversation summary.
        """

        summary = summary.strip()

        if not summary:
            raise ValueError(
                "Conversation summary cannot be empty."
            )

        conversation.summary = summary

        return (
            self.conversation_repository
            .update(
                conversation
            )
        )