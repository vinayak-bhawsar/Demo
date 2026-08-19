from pydantic import BaseModel, EmailStr, Field, model_validator


class SignupRequest(BaseModel):
    """
    Request schema for user registration.

    Validates the user's basic registration information before
    passing the data to the authentication service.
    """

    name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="User's full name.",
    )

    email: EmailStr = Field(
        ...,
        description="User's email address.",
    )

    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="User's password.",
    )

    confirm_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password confirmation.",
    )

    @model_validator(mode="after")
    def validate_passwords(self):
        """
        Ensure that password and confirm_password match.
        """

        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")

        return self


class SignupResponse(BaseModel):
    """
    Response returned after successful user registration.
    """

    message: str
    user_id: str
    name: str
    email: EmailStr


class LoginRequest(BaseModel):
    """
    Request schema for user login.
    """

    email: EmailStr = Field(
        ...,
        description="Registered user email address.",
    )

    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="User's password.",
    )


class TokenResponse(BaseModel):
    """
    Response returned after successful authentication.
    """

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshTokenRequest(BaseModel):
    """
    Request schema for refreshing an access token.
    """

    refresh_token: str = Field(
        ...,
        min_length=1,
        description="JWT refresh token.",
    )


class AccessTokenResponse(BaseModel):
    """
    Response returned after successfully refreshing
    an access token.
    """

    access_token: str
    token_type: str = "bearer"