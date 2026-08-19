from uuid import UUID

from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    """
    Response schema returned after a document is uploaded.
    """

    id: UUID
    filename: str
    file_type: str
    file_size: int
    status: str

    model_config = {
        "from_attributes": True
    }


class ConversationRequest(BaseModel):
    """
    Request schema for asking a question in a conversation.
    """

    conversation_id: UUID | None = None

    message: str = Field(
        ...,
        min_length=1,
        max_length=5000,
    )


class ConversationResponse(BaseModel):
    """
    Response schema returned after processing a conversation.
    """

    conversation_id: UUID
    message: str
    answer: str