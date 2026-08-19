from qdrant_client import QdrantClient

from core.settings import settings
from app.logger import logger


# -------------------------------------------------------------------
# Qdrant Client
# -------------------------------------------------------------------
# Creates a reusable Qdrant client using the connection details
# configured in the environment variables.
# -------------------------------------------------------------------

qdrant_client = QdrantClient(
    url=settings.QDRANT_URL,
    api_key=settings.QDRANT_API_KEY,
)


# -------------------------------------------------------------------
# Qdrant Connection Check
# -------------------------------------------------------------------

def check_qdrant_connection() -> None:
    """
    Verify that the application can connect to Qdrant.

    Raises:
        Exception: If the Qdrant connection cannot be established.
    """

    try:
        qdrant_client.get_collections()

        logger.info(
            "Qdrant connected successfully."
        )

    except Exception:
        logger.exception(
            "Qdrant connection failed."
        )

        raise