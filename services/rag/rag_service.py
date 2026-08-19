from uuid import UUID

from sqlalchemy.orm import Session

from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
)

from langchain_core.prompts import (
    ChatPromptTemplate,
    MessagesPlaceholder,
)

from app.logger import logger

from services.rag.chat_model_service import (
    ChatModelService,
)

from services.rag.retrieval_service import (
    RetrievalService,
)

from models.conversation.conversation import (
    Conversation,
)

from services.conversation.history_service import (
    HistoryService,
)

from services.conversation.conversation_service import (
    ConversationService,
)


class RAGService:
    """
    Orchestrates the complete Retrieval-Augmented Generation pipeline.

    Responsibilities:

        1. Validate the user's question.
        2. Classify the question.
        3. Retrieve relevant document chunks when required.
        4. Build document context.
        5. Load conversation history.
        6. Maintain conversation summary.
        7. Build the LangChain prompt.
        8. Send the prompt to the Groq model.
        9. Save user and assistant messages.

    This service does NOT:

        - Upload files.
        - Validate uploaded files.
        - Generate embeddings directly.
        - Communicate directly with Qdrant.
        - Handle authentication.
        - Handle database operations directly.
    """

    # ===============================================================
    # Configuration
    # ===============================================================

    DEFAULT_TOP_K = 5

    MAX_TOP_K = 10

    SUMMARY_THRESHOLD = 10

    RECENT_MESSAGE_LIMIT = 10

    MAX_CONTEXT_LENGTH = 12000

    MIN_RELEVANCE_SCORE = 0.60

    # ===============================================================
    # Initialization
    # ===============================================================

    def __init__(
        self,
        db: Session,
    ) -> None:
        """
        Initialize RAG service.
        """

        # -----------------------------------------------------------
        # Retrieval
        # -----------------------------------------------------------

        self.retrieval_service = RetrievalService()

        # -----------------------------------------------------------
        # Chat model
        # -----------------------------------------------------------

        self.chat_model_service = ChatModelService()

        # -----------------------------------------------------------
        # Conversation services
        # -----------------------------------------------------------

        self.history_service = HistoryService()

        self.conversation_service = (
            ConversationService(db)
        )

        # -----------------------------------------------------------
        # Main prompt
        # -----------------------------------------------------------

        self.prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    """
You are a helpful AI assistant.

You have access to:

1. Conversation summary
2. Recent conversation history
3. Retrieved document context

Follow these rules carefully.

------------------------------------------------
DOCUMENT QUESTIONS
------------------------------------------------

If the question is related to the user's uploaded
documents, use the provided document context as
the primary source.

Do not invent information that is not supported
by the document context.

If the retrieved document context does not contain
the answer, clearly say that the information could
not be found in the uploaded documents.

------------------------------------------------
GENERAL QUESTIONS
------------------------------------------------

If the question is a general knowledge question
and no document context is provided, answer using
your general knowledge.

For example:

"What is FastAPI?"

can be answered using your general knowledge.

Do NOT say that the answer is unavailable simply
because there is no document context.

------------------------------------------------
CONVERSATION HISTORY
------------------------------------------------

Use the conversation summary and recent history
to understand references to previous messages.

For example:

User:
"What authentication method is described?"

Assistant:
"The document describes OAuth2."

User:
"Explain that again."

The phrase "that" refers to OAuth2.

------------------------------------------------
IMPORTANT
------------------------------------------------

Never claim that general knowledge came from the
user's uploaded documents.

Never use unrelated document information as
evidence for an answer.

If document context is provided, use it for
document-related questions.

If document context is not provided, answer
normally using your general knowledge.

Do not invent information.

Conversation summary:
{summary}

Document context:
{context}
                    """,
                ),

                MessagesPlaceholder(
                    variable_name="history",
                ),

                (
                    "human",
                    "{question}",
                ),
            ]
        )

    # ===============================================================
    # Question Classification
    # ===============================================================

    def _classify_question(
        self,
        question: str,
        history,
        summary: str,
    ) -> str:
        """
        Determine whether the question requires
        document retrieval.

        Returns:

            DOCUMENT
                Question requires uploaded documents.

            GENERAL
                Question can be answered using
                general model knowledge.
        """

        logger.info(
            "DEBUG QUESTION: %s",
            question,
        )

        # -----------------------------------------------------------
        # Convert history to text
        # -----------------------------------------------------------

        history_text_parts: list[str] = []

        for message in history:

            content = getattr(
                message,
                "content",
                "",
            )

            if not content:
                continue

            role = message.__class__.__name__

            history_text_parts.append(
                f"{role}: {content}"
            )

        history_text = "\n".join(
            history_text_parts
        )

        if not history_text:

            history_text = (
                "No previous conversation history."
            )

        # -----------------------------------------------------------
        # Classification prompt
        # -----------------------------------------------------------

        classification_messages = [
            SystemMessage(
                content="""
You are a question classifier for a RAG chatbot.

Your job is to determine whether the user's
current question requires information from
their uploaded documents.

Return ONLY one word:

DOCUMENT

or

GENERAL

Choose DOCUMENT when:

- The user explicitly asks about an uploaded document.
- The user says "my document", "my PDF",
  "uploaded file", etc.
- The user asks what the document says.
- The user asks for information expected to
  come from the uploaded files.
- The user asks a follow-up referring to information
  previously discussed from a document.

Choose GENERAL when:

- The user asks a normal general knowledge question.
- The question does not require uploaded documents.
- The user asks about programming concepts.
- The user asks definitions.
- The user asks mathematics.
- The user asks normal technical questions without
  referring to uploaded documents.

Examples:

"What is FastAPI?"
=> GENERAL

"What is Python?"
=> GENERAL

"Explain REST API"
=> GENERAL

"What does my PDF say about REST API?"
=> DOCUMENT

"According to my uploaded document, what is JWT?"
=> DOCUMENT

"Explain the authentication section of my PDF"
=> DOCUMENT

Important:

Use conversation history and summary to understand
follow-up questions.

Return ONLY:

DOCUMENT

or

GENERAL
                """,
            ),
            HumanMessage(
                content=(
                    f"Conversation summary:\n"
                    f"{summary}\n\n"
                    f"Recent conversation:\n"
                    f"{history_text}\n\n"
                    f"Current question:\n"
                    f"{question}"
                ),
            ),
        ]

        # -----------------------------------------------------------
        # Call classifier model
        # -----------------------------------------------------------

        try:

            response = (
                self.chat_model_service.chat_model.invoke(
                    classification_messages
                )
            )

        except Exception:

            logger.exception(
                "Question classification failed. "
                "Defaulting to GENERAL."
            )

            return "GENERAL"

        content = response.content

        logger.info(
            "DEBUG CLASSIFIER RESPONSE: %s",
            content,
        )

        if not isinstance(
            content,
            str,
        ):

            logger.warning(
                "Classifier returned invalid content. "
                "Defaulting to GENERAL."
            )

            return "GENERAL"

        classification = (
            content
            .strip()
            .upper()
        )

        # -----------------------------------------------------------
        # Normalize classifier response
        # -----------------------------------------------------------

        if "DOCUMENT" in classification:

            classification = "DOCUMENT"

        elif "GENERAL" in classification:

            classification = "GENERAL"

        else:

            logger.warning(
                "Unknown question classification: %s. "
                "Defaulting to GENERAL.",
                classification,
            )

            classification = "GENERAL"

        logger.info(
            "DEBUG QUESTION TYPE: %s",
            classification,
        )

        return classification

    # ===============================================================
    # Conversation Summary
    # ===============================================================

    def _update_conversation_summary(
        self,
        conversation: Conversation,
        messages,
    ) -> None:
        """
        Update the long-term conversation summary
        when enough messages exist.
        """

        if len(messages) <= self.SUMMARY_THRESHOLD:
            return

        # -----------------------------------------------------------
        # Keep recent messages as direct history
        # -----------------------------------------------------------

        messages_to_summarize = messages[
            :-self.RECENT_MESSAGE_LIMIT
        ]

        if not messages_to_summarize:
            return

        # -----------------------------------------------------------
        # Convert database messages
        # to LangChain messages
        # -----------------------------------------------------------

        langchain_messages = (
            self.history_service.to_langchain_messages(
                messages_to_summarize
            )
        )

        if not langchain_messages:
            return

        # -----------------------------------------------------------
        # Existing summary
        # -----------------------------------------------------------

        existing_summary = (
            conversation.summary
            or None
        )

        # -----------------------------------------------------------
        # Generate summary
        # -----------------------------------------------------------

        updated_summary = (
            self.chat_model_service.generate_summary(
                messages=langchain_messages,
                existing_summary=existing_summary,
            )
        )

        updated_summary = (
            updated_summary.strip()
        )

        if not updated_summary:

            logger.warning(
                "Conversation summary generation "
                "returned an empty summary. "
                "conversation_id=%s",
                conversation.id,
            )

            return

        # -----------------------------------------------------------
        # FIX:
        #
        # ConversationService.update_summary()
        # currently expects:
        #
        # conversation=conversation
        #
        # not:
        #
        # conversation_id=...
        # -----------------------------------------------------------

        self.conversation_service.update_summary(
            conversation=conversation,
            summary=updated_summary,
        )

        logger.info(
            "Conversation summary updated successfully. "
            "conversation_id=%s",
            conversation.id,
        )

    # ===============================================================
    # Build Document Context
    # ===============================================================

    def _build_document_context(
        self,
        results,
    ) -> str:
        """
        Build document context from Qdrant results.
        """

        context_parts: list[str] = []

        for index, result in enumerate(
            results,
            start=1,
        ):

            payload = result.payload

            if not payload:

                logger.warning(
                    "Retrieved result %d has no payload.",
                    index,
                )

                continue

            text = payload.get(
                "text"
            )

            if not text:

                logger.warning(
                    "Retrieved result %d has no text.",
                    index,
                )

                continue

            filename = payload.get(
                "filename",
                "Unknown document",
            )

            page = payload.get(
                "page",
                "Unknown",
            )

            document_id = payload.get(
                "document_id",
                "Unknown",
            )

            logger.info(
                "Retrieved chunk %d | "
                "score=%.4f | "
                "document=%s | "
                "filename=%s | "
                "page=%s",
                index,
                result.score,
                document_id,
                filename,
                page,
            )

            context_parts.append(
                (
                    f"Source: {filename}\n"
                    f"Document ID: {document_id}\n"
                    f"Page: {page}\n"
                    f"Content:\n{text}"
                )
            )

        # -----------------------------------------------------------
        # No context
        # -----------------------------------------------------------

        if not context_parts:

            return (
                "No relevant document context was found."
            )

        context = "\n\n---\n\n".join(
            context_parts
        )

        # -----------------------------------------------------------
        # Limit context size
        # -----------------------------------------------------------

        if len(context) > self.MAX_CONTEXT_LENGTH:

            logger.info(
                "Context exceeded maximum length. "
                "Truncating from %d to %d characters.",
                len(context),
                self.MAX_CONTEXT_LENGTH,
            )

            context = context[
                :self.MAX_CONTEXT_LENGTH
            ]

        return context

    # ===============================================================
    # Stream Answer
    # ===============================================================

    def stream_answer(
        self,
        question: str,
        user_id: UUID,
        conversation: Conversation,
        top_k: int | None = None,
    ):
        """
        Generate an answer as a stream.

        The complete RAG pipeline is kept the same as answer():
        - Validate question
        - Load recent history
        - Load conversation summary
        - Classify question
        - Retrieve documents when required
        - Build document context
        - Save the user message
        - Load complete history
        - Update conversation summary when required
        - Build the final prompt
        - Stream the Groq response
        - Save the complete assistant response

        The method yields text chunks immediately while also
        collecting the complete response so it can be persisted
        as one assistant message after streaming finishes.
        """

        # ===========================================================
        # 1. Validate question
        # ===========================================================

        question = question.strip()

        if not question:
            raise ValueError(
                "Question cannot be empty."
            )

        # ===========================================================
        # 2. Determine top_k
        # ===========================================================

        limit = (
            top_k
            if top_k is not None
            else self.DEFAULT_TOP_K
        )

        if limit <= 0:
            raise ValueError(
                "top_k must be greater than zero."
            )

        limit = min(
            limit,
            self.MAX_TOP_K,
        )

        logger.info(
            "Starting streaming chat query. "
            "user_id=%s, conversation_id=%s, top_k=%d",
            user_id,
            conversation.id,
            limit,
        )

        # ===========================================================
        # 3. Get previous conversation history
        # ===========================================================

        recent_messages = (
            self.conversation_service
            .get_recent_messages(
                conversation_id=conversation.id,
                limit=self.RECENT_MESSAGE_LIMIT,
            )
        )

        history = (
            self.history_service
            .to_langchain_messages(
                recent_messages
            )
        )

        logger.info(
            "Loaded %d recent messages for streaming.",
            len(recent_messages),
        )

        # ===========================================================
        # 4. Get conversation summary
        # ===========================================================

        summary = (
            conversation.summary
            or "No previous conversation summary."
        )

        # ===========================================================
        # 5. Classify question
        # ===========================================================

        question_type = (
            self._classify_question(
                question=question,
                history=history,
                summary=summary,
            )
        )

        logger.info(
            "Streaming question classified as: %s",
            question_type,
        )

        # ===========================================================
        # 6. Retrieve documents if required
        # ===========================================================

        results = []

        if question_type == "DOCUMENT":

            logger.info(
                "Document question detected. "
                "Starting Qdrant retrieval for streaming. "
                "user_id=%s",
                user_id,
            )

            results = (
                self.retrieval_service.retrieve(
                    question=question,
                    user_id=user_id,
                    limit=limit,
                )
            )

            logger.info(
                "Qdrant returned %d results.",
                len(results),
            )

            results = [
                result
                for result in results
                if result.score
                >= self.MIN_RELEVANCE_SCORE
            ]

            logger.info(
                "After relevance filtering: %d results.",
                len(results),
            )

        else:

            logger.info(
                "General question detected. "
                "Skipping Qdrant retrieval."
            )

        # ===========================================================
        # 7. Build document context
        # ===========================================================

        if question_type == "DOCUMENT":

            context = (
                self._build_document_context(
                    results
                )
            )

        else:

            context = (
                "No document retrieval was performed "
                "because this is a general knowledge question."
            )

        # ===========================================================
        # 8. Save user message
        # ===========================================================

        self.conversation_service.add_message(
            conversation_id=conversation.id,
            role="user",
            content=question,
        )

        # ===========================================================
        # 9. Get complete history
        # ===========================================================

        messages = (
            self.conversation_service.get_history(
                conversation_id=conversation.id,
            )
        )

        logger.info(
            "Complete conversation history loaded for streaming. "
            "conversation_id=%s, messages=%s",
            conversation.id,
            len(messages),
        )

        # ===========================================================
        # 10. Update summary if required
        # ===========================================================

        self._update_conversation_summary(
            conversation=conversation,
            messages=messages,
        )

        # ===========================================================
        # 11. Refresh summary
        # ===========================================================

        summary = (
            conversation.summary
            or "No previous conversation summary."
        )

        # ===========================================================
        # 12. Refresh recent history
        # ===========================================================

        recent_messages = (
            self.conversation_service
            .get_recent_messages(
                conversation_id=conversation.id,
                limit=self.RECENT_MESSAGE_LIMIT,
            )
        )

        history = (
            self.history_service
            .to_langchain_messages(
                recent_messages
            )
        )

        # ===========================================================
        # 13. Build final LangChain prompt
        # ===========================================================

        formatted_prompt = (
            self.prompt.invoke(
                {
                    "summary": summary,
                    "history": history,
                    "context": context,
                    "question": question,
                }
            )
        )

        logger.info(
            "Final streaming prompt created. "
            "question_type=%s",
            question_type,
        )

        # ===========================================================
        # 14. Stream answer from Groq
        # ===========================================================

        logger.info(
            "Starting Groq streaming. "
            "question_type=%s, user_id=%s",
            question_type,
            user_id,
        )

        full_answer = ""

        try:

            for chunk in self.chat_model_service.stream(
                formatted_prompt
            ):

                if not chunk:
                    continue

                full_answer += chunk

                yield chunk

        except Exception:

            logger.exception(
                "Failed while streaming chat response. "
                "user_id=%s, conversation_id=%s",
                user_id,
                conversation.id,
            )

            raise

        # ===========================================================
        # 15. Validate complete answer
        # ===========================================================

        full_answer = full_answer.strip()

        if not full_answer:

            logger.warning(
                "Chat model returned an empty streaming answer. "
                "user_id=%s, conversation_id=%s",
                user_id,
                conversation.id,
            )

            return

        # ===========================================================
        # 16. Save complete assistant answer
        # ===========================================================

        self.conversation_service.add_message(
            conversation_id=conversation.id,
            role="assistant",
            content=full_answer,
        )

        # ===========================================================
        # 17. Streaming completed
        # ===========================================================

        logger.info(
            "Chat streaming completed successfully. "
            "question_type=%s, "
            "user_id=%s, "
            "conversation_id=%s",
            question_type,
            user_id,
            conversation.id,
        )

    # ===============================================================
    # Answer
    # ===============================================================

    def answer(
        self,
        question: str,
        user_id: UUID,
        conversation: Conversation,
        top_k: int | None = None,
    ) -> str:
        """
        Generate an answer using:

        - Conversation history
        - Conversation summary
        - Qdrant document context when required
        - Groq LLM
        """

        # ===========================================================
        # 1. Validate question
        # ===========================================================

        question = question.strip()

        if not question:

            raise ValueError(
                "Question cannot be empty."
            )

        # ===========================================================
        # 2. Determine top_k
        # ===========================================================

        limit = (
            top_k
            if top_k is not None
            else self.DEFAULT_TOP_K
        )

        if limit <= 0:

            raise ValueError(
                "top_k must be greater than zero."
            )

        limit = min(
            limit,
            self.MAX_TOP_K,
        )

        logger.info(
            "Starting chat query. "
            "user_id=%s, conversation_id=%s, top_k=%d",
            user_id,
            conversation.id,
            limit,
        )

        # ===========================================================
        # 3. Get previous conversation history
        # ===========================================================

        logger.info(
            "Loading conversation history. "
            "conversation_id=%s",
            conversation.id,
        )

        recent_messages = (
            self.conversation_service
            .get_recent_messages(
                conversation_id=conversation.id,
                limit=self.RECENT_MESSAGE_LIMIT,
            )
        )

        logger.info(
            "Loaded %d recent messages.",
            len(recent_messages),
        )

        history = (
            self.history_service
            .to_langchain_messages(
                recent_messages
            )
        )

        # ===========================================================
        # 4. Get conversation summary
        # ===========================================================

        summary = (
            conversation.summary
            or "No previous conversation summary."
        )

        # ===========================================================
        # 5. Classify question
        # ===========================================================

        question_type = (
            self._classify_question(
                question=question,
                history=history,
                summary=summary,
            )
        )

        logger.info(
            "Question classified as: %s",
            question_type,
        )

        # ===========================================================
        # 6. Retrieve documents if required
        # ===========================================================

        results = []

        if question_type == "DOCUMENT":

            logger.info(
                "Document question detected. "
                "Starting Qdrant retrieval. "
                "user_id=%s",
                user_id,
            )

            results = (
                self.retrieval_service.retrieve(
                    question=question,
                    user_id=user_id,
                    limit=limit,
                )
            )

            logger.info(
                "Qdrant returned %d results.",
                len(results),
            )

            # -------------------------------------------------------
            # Relevance filtering
            # -------------------------------------------------------

            results = [
                result
                for result in results
                if result.score
                >= self.MIN_RELEVANCE_SCORE
            ]

            logger.info(
                "After relevance filtering: %d results.",
                len(results),
            )

        else:

            logger.info(
                "General question detected. "
                "Skipping Qdrant retrieval."
            )

        # ===========================================================
        # 7. Build document context
        # ===========================================================

        if question_type == "DOCUMENT":

            context = (
                self._build_document_context(
                    results
                )
            )

        else:

            context = (
                "No document retrieval was performed "
                "because this is a general knowledge question."
            )

        # ===========================================================
        # 8. Save user message
        # ===========================================================

        logger.info(
            "Saving user message. "
            "conversation_id=%s",
            conversation.id,
        )

        self.conversation_service.add_message(
            conversation_id=conversation.id,
            role="user",
            content=question,
        )

        # ===========================================================
        # 9. Get complete history
        # ===========================================================

        messages = (
            self.conversation_service.get_history(
                conversation_id=conversation.id,
                
            )
        )
        
        logger.info(
            "Complete conversation history loaded. "
            "conversation_id=%s, messages=%s",
            conversation.id,
            len(messages),
        )

        for message in messages:
            logger.info(
                "DATABASE HISTORY | role=%s | content=%s",
                message.role,
                message.content,
            )

            logger.info(
                "Conversation now contains %d messages.",
                len(messages),
            )

        # ===========================================================
        # 10. Update summary if required
        # ===========================================================

        self._update_conversation_summary(
            conversation=conversation,
            messages=messages,
        )

        # ===========================================================
        # 11. Refresh summary
        # ===========================================================

        summary = (
            conversation.summary
            or "No previous conversation summary."
        )

        # ===========================================================
        # 12. Refresh recent history
        # ===========================================================

        recent_messages = (
            self.conversation_service
            .get_recent_messages(
                conversation_id=conversation.id,
                limit=self.RECENT_MESSAGE_LIMIT,
            )
        )

        history = (
            self.history_service
            .to_langchain_messages(
                recent_messages
            )
        )

        logger.info(
            "Final history contains %d messages.",
            len(history),
        )

        # ===========================================================
        # 13. Build final LangChain prompt
        # ===========================================================

        formatted_prompt = (
            self.prompt.invoke(
                {
                    "summary": summary,
                    "history": history,
                    "context": context,
                    "question": question,
                }
            )
        )

        logger.info(
            "DEBUG FINAL PROMPT CREATED. "
            "question_type=%s",
            question_type,
        )

        # ===========================================================
        # 14. Generate answer
        # ===========================================================

        logger.info(
            "Sending prompt to Groq. "
            "question_type=%s, user_id=%s",
            question_type,
            user_id,
        )

        answer = (
            self.chat_model_service.generate(
                formatted_prompt
            )
        )

        # ===========================================================
        # 15. Validate answer
        # ===========================================================

        answer = answer.strip()

        if not answer:

            logger.warning(
                "Chat model returned an empty answer. "
                "user_id=%s",
                user_id,
            )

            return (
                "I was unable to generate an answer."
            )

        # ===========================================================
        # 16. Save assistant answer
        # ===========================================================

        logger.info(
            "Saving assistant message. "
            "conversation_id=%s",
            conversation.id,
        )

        self.conversation_service.add_message(
            conversation_id=conversation.id,
            role="assistant",
            content=answer,
        )

        # ===========================================================
        # 17. Return answer
        # ===========================================================

        logger.info(
            "Chat answer generated successfully. "
            "question_type=%s, "
            "user_id=%s, "
            "conversation_id=%s",
            question_type,
            user_id,
            conversation.id,
        )

        return answer