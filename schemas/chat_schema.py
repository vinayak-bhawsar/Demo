from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """
    Request body for chat.
    """

    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
    )

    conversation_id: UUID | None = Field(
        default=None,
        description="Existing conversation ID. Leave empty to create a new conversation.",
    )


class ChatResponse(BaseModel):
    """
    Response returned from chat.
    """

    answer: str

    conversation_id: UUID