from langchain_core.messages import (
    BaseMessage,
    HumanMessage,
    SystemMessage,
)

from langchain_core.prompt_values import PromptValue

from langchain_groq import ChatGroq

from app.logger import logger
from core.settings import settings


class ChatModelService:
    """
    Service responsible for interacting with the configured
    chat model through LangChain.
    """

    def __init__(self) -> None:
        """
        Initialize the Groq chat model.
        """

        self.chat_model = ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model=settings.GROQ_MODEL,
            temperature=0,
        )

    # =============================================================
    # Generate Response
    # =============================================================

    def generate(
        self,
        prompt: PromptValue | list[BaseMessage],
    ) -> str:
        """
        Generate a complete response from the chat model.

        The prompt can be either:

        1. A LangChain PromptValue
        2. A list of LangChain messages

        Returns:
            Generated response text.
        """

        try:

            response = self.chat_model.invoke(
                prompt
            )

            content = response.content

            if not isinstance(
                content,
                str,
            ):
                raise ValueError(
                    "Chat model returned an invalid response."
                )

            content = content.strip()

            if not content:
                raise ValueError(
                    "Chat model returned an empty response."
                )

            return content

        except Exception:

            logger.exception(
                "Chat model generation failed."
            )

            raise

    # =============================================================
    # Stream Response
    # =============================================================

    def stream(
        self,
        prompt: PromptValue | list[BaseMessage],
    ):
        """
        Stream the response from the chat model.

        Yields:
            Small pieces of the model response as they
            are generated.
        """

        try:

            for chunk in self.chat_model.stream(
                prompt
            ):

                content = chunk.content

                if not content:
                    continue

                if not isinstance(
                    content,
                    str,
                ):
                    continue

                yield content

        except Exception:

            logger.exception(
                "Chat model streaming failed."
            )

            raise

    # =============================================================
    # Generate Conversation Summary
    # =============================================================

    def generate_summary(
        self,
        messages: list[BaseMessage],
        existing_summary: str | None = None,
    ) -> str:
        """
        Generate or update a conversation summary.

        Args:
            messages:
                Conversation messages that should be summarized.

            existing_summary:
                Previously generated conversation summary.

        Returns:
            Updated conversation summary.
        """

        if not messages:

            return (
                existing_summary
                or ""
            )

        previous_summary = (
            existing_summary
            or "No previous conversation summary."
        )

        # ---------------------------------------------------------
        # Summary prompt
        # ---------------------------------------------------------

        summary_prompt = [

            SystemMessage(
                content=(
                    "You are a conversation summarizer. "
                    "Create a concise summary of the conversation. "
                    "Preserve important facts, user goals, "
                    "technical decisions, and important context. "
                    "Do not invent information."
                )
            ),

            HumanMessage(
                content=(
                    f"Existing summary:\n"
                    f"{previous_summary}\n\n"

                    f"Recent conversation:\n"
                    f"{self._format_messages(messages)}\n\n"

                    "Create an updated summary."
                )
            ),
        ]

        try:

            response = self.chat_model.invoke(
                summary_prompt
            )

            content = response.content

            if not isinstance(
                content,
                str,
            ):
                raise ValueError(
                    "Chat model returned an invalid summary."
                )

            content = content.strip()

            if not content:
                raise ValueError(
                    "Chat model returned an empty summary."
                )

            return content

        except Exception:

            logger.exception(
                "Conversation summary generation failed."
            )

            raise

    # =============================================================
    # Format Messages
    # =============================================================

    @staticmethod
    def _format_messages(
        messages: list[BaseMessage],
    ) -> str:
        """
        Convert LangChain messages into readable text
        for the summary prompt.
        """

        formatted_messages: list[str] = []

        for message in messages:

            if isinstance(
                message,
                SystemMessage,
            ):

                role = "System"

            elif isinstance(
                message,
                HumanMessage,
            ):

                role = "User"

            else:

                role = "Assistant"

            formatted_messages.append(
                f"{role}: {message.content}"
            )

        return "\n".join(
            formatted_messages
        )