class AppException(Exception):
    status_code: int = 500
    error_type: str = "APPLICATION_ERROR"
    message: str = "An application error occurred."

    def __init__(
        self,
        detail: str | None = None,
        *,
        status_code: int | None = None,
        error_type: str | None = None,
    ) -> None:
        self.detail = detail or self.message

        if status_code is not None:
            self.status_code = status_code

        if error_type is not None:
            self.error_type = error_type

        super().__init__(self.detail)


class ValidationAppException(AppException):
    status_code = 400
    error_type = "VALIDATION_ERROR"
    message = "Invalid request."


class AuthenticationAppException(AppException):
    status_code = 401
    error_type = "AUTHENTICATION_ERROR"
    message = "Authentication failed."


class AuthorizationAppException(AppException):
    status_code = 403
    error_type = "AUTHORIZATION_ERROR"
    message = "You do not have permission to access this resource."


class ConversationNotFoundException(AppException):
    status_code = 404
    error_type = "CONVERSATION_NOT_FOUND"
    message = "Conversation not found."


class ResourceNotFoundException(AppException):
    status_code = 404
    error_type = "RESOURCE_NOT_FOUND"
    message = "Requested resource was not found."


class ConflictAppException(AppException):
    status_code = 409
    error_type = "CONFLICT_ERROR"
    message = "The request conflicts with the current state."


class LLMException(AppException):
    status_code = 502
    error_type = "LLM_ERROR"
    message = "Failed to generate a response from the language model."


class QdrantException(AppException):
    status_code = 503
    error_type = "QDRANT_ERROR"
    message = "Vector database service is unavailable."


class EmbeddingException(AppException):
    status_code = 503
    error_type = "EMBEDDING_ERROR"
    message = "Embedding service is unavailable."