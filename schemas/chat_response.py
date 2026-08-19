from uuid import UUID

from pydantic import BaseModel


class ChatResponse(BaseModel):
    conversation_id: UUID
    answer: str