from pathlib import Path
from fastapi.responses import StreamingResponse
import json

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)

from sqlalchemy.orm import Session

from app.logger import logger

from core.database import get_db
from core.dependencies import get_current_user

from models.user.user import User

from schemas.chat_schema import (
    ChatRequest,
)

from services.conversation.conversation_service import (
    ConversationService,
)

from services.rag.ingestion_service import (
    IngestionService,
)

from services.rag.rag_service import (
    RAGService,
)

from services.rag.upload_service import (
    UploadService,
)
from schemas.api_response import APIResponse
from schemas.chat_response import ChatResponse

from core.exceptions import (
    AppException,
    ConversationNotFoundException,
    ValidationAppException,
)


# =================================================================
# Router
# =================================================================

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


# =================================================================
# Upload Directory
# =================================================================

UPLOAD_DIR = Path("uploads")

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# =================================================================
# Upload Document
# =================================================================

@router.post(
    "/upload",
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Upload and ingest a document for the authenticated user.
    """

    upload_service = UploadService(db)

    ingestion_service = IngestionService()
 
    try:

        # ---------------------------------------------------------
        # 1. Read uploaded file
        # ---------------------------------------------------------

        logger.info(
            "Document upload started. user_id=%s filename=%s",
            current_user.id,
            file.filename,
        )

        file_content = file.file.read()

        file_size = len(file_content)

        logger.info(
            "File read successfully. size=%d bytes",
            file_size,
        )

        # ---------------------------------------------------------
        # 2. Validate file and create database record
        # ---------------------------------------------------------

        document = (
            upload_service.create_document_record(
                file=file,
                user_id=current_user.id,
                file_size=file_size,
            )
        )

        logger.info(
            "Document database record created. "
            "document_id=%s",
            document.id,
        )

        # ---------------------------------------------------------
        # 3. Save physical file
        # ---------------------------------------------------------

        file_path = (
            UPLOAD_DIR
            / f"{document.id}.{document.file_type}"
        )

        file_path.write_bytes(
            file_content
        )

        logger.info(
            "Physical file saved. path=%s",
            file_path,
        )

        # ---------------------------------------------------------
        # 4. Update status → processing
        # ---------------------------------------------------------

        document.status = "processing"

        db.commit()

        db.refresh(document)

        logger.info(
            "Document status changed to processing. "
            "document_id=%s",
            document.id,
        )

        # ---------------------------------------------------------
        # 5. Run RAG ingestion
        # ---------------------------------------------------------

        logger.info(
            "Starting document ingestion. "
            "document_id=%s",
            document.id,
        )

        chunks_count = (
            ingestion_service.ingest_document(
                file_path=str(file_path),
                file_type=document.file_type,
                user_id=current_user.id,
                document_id=document.id,
                filename=document.filename,
            )
        )

        logger.info(
            "Document ingestion completed. "
            "document_id=%s chunks=%s",
            document.id,
            chunks_count,
        )

        # ---------------------------------------------------------
        # 6. Update status → completed
        # ---------------------------------------------------------

        document.status = "completed"

        db.commit()

        db.refresh(document)

        logger.info(
            "Document processing completed successfully. "
            "document_id=%s",
            document.id,
        )

        # ---------------------------------------------------------
        # 7. Return response
        # ---------------------------------------------------------

        return {
            "message": "Document uploaded successfully.",
            "document_id": str(document.id),
            "filename": document.filename,
            "status": document.status,
            "chunks": chunks_count,
        }

    except ValueError as exc:

        db.rollback()

        logger.warning(
            "Invalid document upload. "
            "user_id=%s error=%s",
            current_user.id,
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        db.rollback()

        if "document" in locals():

            try:

                document.status = "failed"

                db.commit()

            except Exception:

                db.rollback()

        logger.exception(
            "Document processing failed. "
            "user_id=%s",
            current_user.id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"{type(exc).__name__}: {exc}",
        ) from exc


# =================================================================
# Chat
# =================================================================

@router.post(
    "/chat",
    status_code=status.HTTP_200_OK,
)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Answer a question using the authenticated user's
    documents and conversation history.

    The response is streamed using Server-Sent Events (SSE).

    If conversation_id is provided:
        Load the existing conversation.

    If conversation_id is not provided:
        Create a new conversation.
    """

    try:

        # =========================================================
        # 1. Create ConversationService
        # =========================================================

        conversation_service = ConversationService(db)

        # =========================================================
        # 2. Get existing conversation OR create new one
        # =========================================================

        if request.conversation_id is not None:

            conversation = conversation_service.get(
                conversation_id=request.conversation_id,
                user_id=current_user.id,
            )

            if conversation is None:

                raise ConversationNotFoundException(
                    "Conversation not found. "
                    "Please provide a valid conversation_id."
                )

        else:

            conversation = conversation_service.create(
                user_id=current_user.id,
            )

            if conversation is None:

                raise AppException(
                    detail="Failed to create conversation.",
                    status_code=500,
                    error_type="CONVERSATION_CREATION_ERROR",
                )

        # =========================================================
        # 3. Final conversation safety check
        # =========================================================

        if conversation is None:

            raise AppException(
                detail="Conversation is unavailable.",
                status_code=500,
                error_type="CONVERSATION_UNAVAILABLE",
            )

        # =========================================================
        # 4. Create RAGService
        # =========================================================

        rag_service = RAGService(db)

        # =========================================================
        # 5. Create streaming generator
        # =========================================================

        def event_generator():
            """
            Convert RAG streaming chunks into Server-Sent Events.

            Events:

                conversation:
                    Sends the conversation ID.

                message:
                    Sends each generated text chunk.

                done:
                    Sends the complete final answer.

                error:
                    Sends structured error information if
                    streaming fails.
            """

            full_answer = ""

            try:

                # -------------------------------------------------
                # Send conversation ID
                # -------------------------------------------------

                yield (
                    "event: conversation\n"
                    f"data: {json.dumps(
                        {
                            "conversation_id": str(
                                conversation.id
                            ),
                        },
                        ensure_ascii=False,
                    )}\n\n"
                )

                # -------------------------------------------------
                # Stream RAG response
                # -------------------------------------------------

                for chunk in rag_service.stream_answer(
                    question=request.question,
                    user_id=current_user.id,
                    conversation=conversation,
                ):

                    if not chunk:
                        continue

                    # ---------------------------------------------
                    # Collect complete answer
                    # ---------------------------------------------

                    full_answer += chunk

                    # ---------------------------------------------
                    # Send current chunk
                    # ---------------------------------------------

                    yield (
                        "event: message\n"
                        f"data: {json.dumps(
                            {
                                "content": chunk,
                            },
                            ensure_ascii=False,
                        )}\n\n"
                    )

                # -------------------------------------------------
                # Send complete final answer
                # -------------------------------------------------

                yield (
                    "event: done\n"
                    f"data: {json.dumps(
                        {
                            "success": True,
                            "status_code": 200,
                            "message": (
                                "Chat response generated "
                                "successfully."
                            ),
                            "answer": full_answer,
                            "conversation_id": str(
                                conversation.id
                            ),
                        },
                        ensure_ascii=False,
                    )}\n\n"
                )

            except ValueError as exc:

                logger.warning(
                    "Streaming validation error. "
                    "user_id=%s error=%s",
                    current_user.id,
                    exc,
                )

                yield (
                    "event: error\n"
                    f"data: {json.dumps(
                        {
                            "success": False,
                            "status_code": 400,
                            "error_type": (
                                "VALIDATION_ERROR"
                            ),
                            "message": str(exc),
                            "conversation_id": str(
                                conversation.id
                            ),
                        },
                        ensure_ascii=False,
                    )}\n\n"
                )

            except Exception:

                logger.exception(
                    "Streaming chat failed. "
                    "user_id=%s conversation_id=%s",
                    current_user.id,
                    conversation.id,
                )

                yield (
                    "event: error\n"
                    f"data: {json.dumps(
                        {
                            "success": False,
                            "status_code": 500,
                            "error_type": "CHAT_ERROR",
                            "message": (
                                "An unexpected error occurred "
                                "while generating the chat response."
                            ),
                            "conversation_id": str(
                                conversation.id
                            ),
                        },
                        ensure_ascii=False,
                    )}\n\n"
                )

        # =========================================================
        # 6. Return SSE response
        # =========================================================

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    # =============================================================
    # AppException
    # =============================================================

    except AppException:

        raise

    # =============================================================
    # ValueError
    # =============================================================

    except ValueError as exc:

        logger.warning(
            "Invalid chat request. "
            "user_id=%s error=%s",
            current_user.id,
            exc,
        )

        raise ValidationAppException(
            str(exc)
        ) from exc

    # =============================================================
    # Unexpected Exception
    # =============================================================

    except Exception as exc:

        logger.exception(
            "Failed to start chat streaming. "
            "user_id=%s",
            current_user.id,
        )

        raise AppException(
            detail=(
                "An unexpected error occurred "
                "while starting the chat stream."
            ),
            status_code=500,
            error_type="CHAT_ERROR",
        ) from exc
