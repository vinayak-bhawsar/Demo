from uuid import UUID

from sqlalchemy.orm import Session

from models.conversation.message import Message


class MessageRepository:
    """
    Handles database operations related to messages.
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    # ---------------------------------------------------------------
    # Create Message
    # ---------------------------------------------------------------

    def create(
        self,
        message: Message,
    ) -> Message:
        """
        Create and save a new message.
        """

        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)

        return message

    # ---------------------------------------------------------------
    # Get All Messages
    # ---------------------------------------------------------------

    def get_by_conversation(
        self,
        conversation_id: UUID,
    ) -> list[Message]:
        """
        Get all messages belonging to a conversation.

        Messages are returned in chronological order.
        """

        return (
            self.db.query(Message)
            .filter(
                Message.conversation_id
                == conversation_id
            )
            .order_by(
                Message.created_at.asc()
            )
            .all()
        )

    # ---------------------------------------------------------------
    # Get Recent Messages
    # ---------------------------------------------------------------

    def get_recent_messages(
        self,
        conversation_id: UUID,
        limit: int = 10,
    ) -> list[Message]:
        """
        Get the most recent messages from a conversation.

        The database first retrieves the newest messages.
        They are then reversed so the final result is in
        chronological order.
        """

        if limit <= 0:
            raise ValueError(
                "Message limit must be greater than zero."
            )

        messages = (
            self.db.query(Message)
            .filter(
                Message.conversation_id
                == conversation_id
            )
            .order_by(
                Message.created_at.desc()
            )
            .limit(limit)
            .all()
        )

        # -----------------------------------------------------------
        # Database result:
        #
        # newest → oldest
        #
        # LangChain needs:
        #
        # oldest → newest
        # -----------------------------------------------------------

        messages.reverse()

        return messages