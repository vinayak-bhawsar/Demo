from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from core.database import get_db
from app.logger import logger
from schemas.auth import SignupRequest, SignupResponse , LoginRequest , TokenResponse , AccessTokenResponse , RefreshTokenRequest
from services.auth.auth_service import AuthService
from models.user.user import User
from core.dependencies import get_current_user




router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/signup",
    response_model=SignupResponse,
    status_code=status.HTTP_201_CREATED,
)
def signup(
    data: SignupRequest,
    db: Session = Depends(get_db),
):
    """
    Register a new user.
    """

    logger.info(
        "Signup request received for email: %s",
        data.email,
    )

    auth_service = AuthService(db)

    try:
        user = auth_service.signup(data)

        logger.info(
            "User registered successfully. user_id=%s",
            user.id,
        )

        return SignupResponse(
            message="User registered successfully.",
            user_id=str(user.id),
            name=user.name,
            email=user.email,
        )

    except ValueError as exc:
        logger.warning(
            "Signup failed for email=%s: %s",
            data.email,
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception:
        logger.exception(
            "Unexpected error during signup for email=%s",
            data.email,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal server error occurred.",
        ) from None

    # -------------------------------------------------------------------
# User Login
# -------------------------------------------------------------------
@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
)
def login(
    data: LoginRequest,
    db: Session = Depends(get_db),
):
    """
    Authenticate a user and return access and refresh tokens.
    """

    logger.info(
        "Login request received for email: %s",
        data.email,
    )

    auth_service = AuthService(db)

    try:
        tokens = auth_service.login(data)

        logger.info(
            "User login successful for email: %s",
            data.email,
        )

        return tokens

    except ValueError as exc:
        logger.warning(
            "Login failed for email=%s: %s",
            data.email,
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    except Exception:
        logger.exception(
            "Unexpected error during login for email=%s",
            data.email,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal server error occurred.",
        ) from None


# -------------------------------------------------------------------
# Refresh Access Token
# -------------------------------------------------------------------
@router.post(
    "/refresh",
    response_model=AccessTokenResponse,
    status_code=status.HTTP_200_OK,
)
def refresh_token(
    data: RefreshTokenRequest,
    db: Session = Depends(get_db),
):
    """
    Generate a new access token using a valid refresh token.
    """

    logger.info("Refresh token request received.")

    auth_service = AuthService(db)

    try:
        access_token = auth_service.refresh_access_token(
            data.refresh_token
        )

        logger.info(
            "Access token refreshed successfully."
        )

        return AccessTokenResponse(
            access_token=access_token,
            token_type="bearer",
        )

    except ValueError as exc:
        logger.warning(
            "Refresh token request failed: %s",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    except Exception:
        logger.exception(
            "Unexpected error while refreshing access token."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal server error occurred.",
        ) from None
        
        
@router.get(
    "/me",
    status_code=status.HTTP_200_OK,
)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return {
        "id": str(current_user.id),
        "name": current_user.name,
        "email": current_user.email,
    }