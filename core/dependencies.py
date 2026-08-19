from fastapi import (
    Depends,
    HTTPException,
    status,
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from sqlalchemy.orm import Session

from core.database import get_db

from models.user.user import User

from utils.jwt import decode_token


# =================================================================
# HTTP Bearer Authentication
# =================================================================

bearer_scheme = HTTPBearer()


# =================================================================
# Get Current User
# =================================================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
) -> User:
    """
    Get the authenticated user from the JWT access token.

    The access token is expected in the HTTP Authorization header:

        Authorization: Bearer <access_token>

    Steps:

        1. Get token from Authorization header.
        2. Decode and validate JWT.
        3. Get user_id from token payload.
        4. Find user in database.
        5. Check whether user is active.
        6. Return authenticated user.
    """

    # -------------------------------------------------------------
    # 1. Get access token
    # -------------------------------------------------------------

    token = credentials.credentials

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token is required.",
        )

    # -------------------------------------------------------------
    # 2. Decode JWT
    # -------------------------------------------------------------

    try:

        payload = decode_token(
            token
        )

    except HTTPException:
        raise

    except Exception:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
        ) from None

    # -------------------------------------------------------------
    # 3. Get user ID from token
    # -------------------------------------------------------------

    user_id = payload.get(
        "sub"
    )

    if not user_id:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token.",
        )

    # -------------------------------------------------------------
    # 4. Find user in database
    # -------------------------------------------------------------

    try:

        user = (
            db.query(User)
            .filter(
                User.id == user_id
            )
            .first()
        )

    except Exception:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve authenticated user.",
        ) from None

    # -------------------------------------------------------------
    # 5. User does not exist
    # -------------------------------------------------------------

    if not user:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )

    # -------------------------------------------------------------
    # 6. Check user status
    # -------------------------------------------------------------

    if not user.is_active:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    # -------------------------------------------------------------
    # 7. Return authenticated user
    # -------------------------------------------------------------

    return user