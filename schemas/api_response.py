from typing import Generic, TypeVar

from pydantic import BaseModel


T = TypeVar("T")


class ErrorDetail(BaseModel):
    type: str
    detail: str


class APIResponse(BaseModel, Generic[T]):
    success: bool
    status_code: int
    message: str
    data: T | None = None
    error: ErrorDetail | None = None