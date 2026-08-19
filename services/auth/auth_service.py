import jwt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models.user.user import User
from repositories.user.user_repository import UserRepository
from schemas.auth import SignupRequest, LoginRequest, TokenResponse
from utils.helper import hash_password, verify_password
from utils.jwt import create_access_token, create_refresh_token, decode_token




class AuthService:
    """
    Service responsible for authentication-related business logic.
    """

    def __init__(self, db: Session):
        """
        Initialize the authentication service.

        Args:
            db: SQLAlchemy database session.
        """

        self.db = db
        self.user_repository = UserRepository(db)

    # ----------------------------------------------------------------
    # Signup
    # ----------------------------------------------------------------
    def signup(self, data: SignupRequest) -> User:
        """
        Register a new user.

        Business rules:
        - Normalize the user's name and email.
        - Prevent duplicate email registration.
        - Hash the user's password.
        - Create the user through the repository.
        - Commit the transaction.
        - Roll back the transaction if an error occurs.

        Args:
            data: Validated signup request.

        Returns:
            Newly created User object.
        """

        # Normalize user input
        name = data.name.strip()
        email = str(data.email).strip().lower()

        # Check whether the email is already registered
        existing_user = self.user_repository.get_by_email(email)

        if existing_user:
            raise ValueError("Email is already registered.")

        # Hash the password before storing it
        hashed_password = hash_password(data.password)

        # Create the SQLAlchemy User object
        user = User(
            name=name,
            email=email,
            hashed_password=hashed_password,
        )

        try:
            # Add the user to the current transaction
            self.user_repository.create(user)

            # Permanently save the transaction
            self.db.commit()

            # Refresh the object with database-generated values
            self.db.refresh(user)

            return user

        except IntegrityError:
            # Undo the current transaction if the database rejects it
            self.db.rollback()

            raise ValueError("Unable to create user.")

        except Exception:
            # Roll back unexpected database/application errors
            self.db.rollback()

            raise

    # ----------------------------------------------------------------
    # Login
    # ----------------------------------------------------------------
    def login(self, data: LoginRequest) -> TokenResponse:
        """
        Authenticate an existing user and generate access and
        refresh tokens.
    
        Business rules:
        - Normalize the email.
        - Find the user by email.
        - Verify the supplied password.
        - Ensure the account is active.
        - Generate access and refresh tokens.
    
        Args:
            data: Validated login request.
    
        Returns:
            Access and refresh tokens.
        """
    
        # Normalize the email before querying the database.
        email = str(data.email).strip().lower()
    
        # Find the user by email.
        user = self.user_repository.get_by_email(email)
    
        # Do not reveal whether the email exists.
        if not user:
            raise ValueError("Invalid email or password.")
    
        # Check whether the account is active.
        if not user.is_active:
            raise ValueError("Invalid email or password.")
    
        # Verify the plain-text password against the stored hash.
        if not verify_password(
            data.password,
            user.hashed_password,
        ):
            raise ValueError("Invalid email or password.")
    
        # Generate a short-lived access token.
        access_token = create_access_token(
            str(user.id)
        )
    
        # Generate a long-lived refresh token.
        refresh_token = create_refresh_token(
            str(user.id)
        )
    
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
        )

    def refresh_access_token(self, refresh_token: str) -> str:
        """
        Generate a new access token using a valid refresh token.

        This application uses stateless JWT refresh tokens.
        The refresh token is not stored in the database.

        Args:
            refresh_token: JWT refresh token.

        Returns:
            Newly generated access token.
        """

        try:
            # Decode the JWT and verify its signature and expiration.
            payload = decode_token(refresh_token)

        except jwt.PyJWTError:
            raise ValueError(
                "Invalid or expired refresh token."
            ) from None

        # Ensure that this token is specifically a refresh token.
        if payload.get("type") != "refresh":
            raise ValueError("Invalid refresh token.")

        # Extract the user ID from the JWT subject claim.
        user_id = payload.get("sub")

        if not user_id:
            raise ValueError("Invalid refresh token.")

        # Find the user associated with the token.
        user = self.user_repository.get_by_id(user_id)

        if not user:
            raise ValueError("User not found.")

        # Do not issue a new access token to an inactive account.
        if not user.is_active:
            raise ValueError("User account is inactive.")

        # Generate only a NEW access token.
        access_token = create_access_token(
            str(user.id)
        )

        return access_token



    