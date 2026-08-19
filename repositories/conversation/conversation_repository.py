from uuid import UUID

from sqlalchemy.orm import Session

from models.conversation.conversation import Conversation


class ConversationRepository:
    """
    Handles database operations related to conversations.
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    # ---------------------------------------------------------------
    # Create Conversation
    # ---------------------------------------------------------------

    def create(
        self,
        conversation: Conversation,
    ) -> Conversation:
        """
        Create and save a new conversation.
        """

        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)

        return conversation

    # ---------------------------------------------------------------
    # Get Conversation By ID
    # ---------------------------------------------------------------

    def get_by_id(
        self,
        conversation_id: UUID,
    ) -> Conversation | None:
        """
        Get a conversation by its ID.
        """

        return (
            self.db.query(Conversation)
            .filter(
                Conversation.id == conversation_id
            )
            .first()
        )

    # ---------------------------------------------------------------
    # Get User Conversations
    # ---------------------------------------------------------------

    def get_by_user(
        self,
        user_id: UUID,
    ) -> list[Conversation]:
        """
        Get all conversations belonging to a user.
        """

        return (
            self.db.query(Conversation)
            .filter(
                Conversation.user_id == user_id
            )
            .order_by(
                Conversation.updated_at.desc()
            )
            .all()
        )

    # ---------------------------------------------------------------
    # Update Conversation
    # ---------------------------------------------------------------

    def update(
        self,
        conversation: Conversation,
    ) -> Conversation:
        """
        Save changes to a conversation.
        """

        self.db.commit()
        self.db.refresh(conversation)

        return conversation

    # ---------------------------------------------------------------
    # Delete Conversation
    # ---------------------------------------------------------------

    def delete(
        self,
        conversation: Conversation,
    ) -> None:
        """
        Delete a conversation.

        Because the Conversation model uses:

            cascade="all, delete-orphan"

        its messages will also be deleted.
        """

        self.db.delete(conversation)
        self.db.commit()