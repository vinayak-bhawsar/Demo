from pwdlib import PasswordHash


# -------------------------------------------------------------------
# Password Hashing
# -------------------------------------------------------------------
# PasswordHash automatically manages password hashing and verification
# using a secure password hashing algorithm.
password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """
    Hash a plain-text password before storing it in the database.

    Args:
        password: Plain-text password provided by the user.

    Returns:
        Securely hashed password.
    """

    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """
    Verify a plain-text password against its stored hash.

    Args:
        plain_password: Password provided during login.
        hashed_password: Password hash stored in the database.

    Returns:
        True if the password matches, otherwise False.
    """

    return password_hash.verify(
        plain_password,
        hashed_password,
    )