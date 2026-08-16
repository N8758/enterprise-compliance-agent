"""
JWT authentication utilities.

Responsibilities:
- Create JWT access tokens.
- Decode JWT tokens.
- Validate token expiration.
- Extract user information from tokens.

Uses:
    python-jose

JWT payload example:

{
    "sub": "user-id",
    "email": "user@example.com",
    "role": "USER",
    "type": "access",
    "exp": 1234567890
}
"""

import os
import uuid
from dotenv import load_dotenv

load_dotenv()


from datetime import (
    datetime,
    timedelta,
    timezone,
)
from typing import Any

from jose import (
    JWTError,
    ExpiredSignatureError,
    jwt,
)


# ============================================================
# CONFIGURATION
# ============================================================

JWT_ALGORITHM = os.getenv(
    "JWT_ALGORITHM",
    "HS256",
)

JWT_SECRET_KEY = os.getenv(
    "JWT_SECRET_KEY",
    "",
)

JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv(
        "JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
        "60",
    )
)


# ============================================================
# SECRET VALIDATION
# ============================================================

def _get_secret_key() -> str:
    """
    Get JWT secret key.

    In production, JWT_SECRET_KEY must be provided
    through environment variables / Azure App Service
    configuration.

    For local development, a fallback is intentionally
    NOT provided because silently using a predictable
    secret is unsafe.
    """

    secret = (
        JWT_SECRET_KEY
        or os.getenv(
            "JWT_SECRET_KEY",
            "",
        )
    )

    if not secret:
        raise RuntimeError(
            "JWT_SECRET_KEY is not configured. "
            "Add JWT_SECRET_KEY to your .env file."
        )

    if len(secret) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY must contain at least "
            "32 characters."
        )

    return secret


# ============================================================
# CREATE ACCESS TOKEN
# ============================================================

def create_access_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a signed JWT access token.

    Args:
        data:
            Claims to include in the JWT.

        expires_delta:
            Optional custom expiration duration.

    Returns:
        Encoded JWT string.
    """

    if not isinstance(
        data,
        dict,
    ):
        raise ValueError(
            "JWT data must be a dictionary."
        )

    # --------------------------------------------------------
    # Copy data so original dictionary is not modified.
    # --------------------------------------------------------

    payload = dict(
        data
    )

    # --------------------------------------------------------
    # Current UTC time.
    # --------------------------------------------------------

    now = datetime.now(
        timezone.utc
    )

    # --------------------------------------------------------
    # Token expiration.
    # --------------------------------------------------------

    if expires_delta is None:

        expires_delta = timedelta(
            minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        )

    expire = (
        now
        + expires_delta
    )

    # --------------------------------------------------------
    # JWT standard claims.
    # --------------------------------------------------------

    payload.setdefault(
        "iat",
        now,
    )

    payload.setdefault(
        "exp",
        expire,
    )

    payload.setdefault(
        "jti",
        str(
            uuid.uuid4()
        ),
    )

    payload.setdefault(
        "type",
        "access",
    )

    # --------------------------------------------------------
    # Encode token.
    # --------------------------------------------------------

    secret = _get_secret_key()

    encoded_jwt = jwt.encode(
        payload,
        secret,
        algorithm=JWT_ALGORITHM,
    )

    return encoded_jwt


# ============================================================
# DECODE TOKEN
# ============================================================

def decode_access_token(
    token: str,
) -> dict[str, Any]:
    """
    Decode and validate a JWT access token.

    Raises:
        ValueError:
            When token is invalid or expired.

    Returns:
        JWT payload.
    """

    if not token:
        raise ValueError(
            "Access token is required."
        )

    # --------------------------------------------------------
    # Remove Bearer prefix if someone passes:
    #
    # Bearer eyJ...
    # --------------------------------------------------------

    token = token.strip()

    if token.lower().startswith(
        "bearer "
    ):

        token = token[
            7:
        ].strip()

    if not token:
        raise ValueError(
            "Access token is empty."
        )

    secret = _get_secret_key()

    try:

        payload = jwt.decode(
            token,
            secret,
            algorithms=[
                JWT_ALGORITHM
            ],
        )

    except ExpiredSignatureError as exc:

        raise ValueError(
            "Access token has expired."
        ) from exc

    except JWTError as exc:

        raise ValueError(
            "Invalid access token."
        ) from exc

    # --------------------------------------------------------
    # Verify token type.
    # --------------------------------------------------------

    token_type = payload.get(
        "type"
    )

    if token_type != "access":

        raise ValueError(
            "Invalid token type."
        )

    # --------------------------------------------------------
    # Verify subject.
    # --------------------------------------------------------

    if not payload.get(
        "sub"
    ):

        raise ValueError(
            "Token does not contain a valid user ID."
        )

    return payload


# ============================================================
# GET CURRENT USER ID
# ============================================================

def get_user_id_from_token(
    token: str,
) -> str:
    """
    Extract user ID from JWT.
    """

    payload = decode_access_token(
        token
    )

    user_id = payload.get(
        "sub"
    )

    if not user_id:
        raise ValueError(
            "User ID is missing from token."
        )

    return str(
        user_id
    )


# ============================================================
# GET USER EMAIL
# ============================================================

def get_email_from_token(
    token: str,
) -> str | None:
    """
    Extract email from JWT.
    """

    payload = decode_access_token(
        token
    )

    email = payload.get(
        "email"
    )

    if email is None:
        return None

    return str(
        email
    )


# ============================================================
# GET USER ROLE
# ============================================================

def get_role_from_token(
    token: str,
) -> str:
    """
    Extract RBAC role from JWT.
    """

    payload = decode_access_token(
        token
    )

    role = payload.get(
        "role"
    )

    if not role:
        raise ValueError(
            "User role is missing from token."
        )

    return str(
        role
    ).upper()


# ============================================================
# GET TOKEN PAYLOAD
# ============================================================

def get_token_payload(
    token: str,
) -> dict[str, Any]:
    """
    Return complete validated JWT payload.
    """

    return decode_access_token(
        token
    )


# ============================================================
# CHECK TOKEN
# ============================================================

def is_token_valid(
    token: str,
) -> bool:
    """
    Return True when token is valid.
    """

    try:

        decode_access_token(
            token
        )

        return True

    except (
        ValueError,
        JWTError,
    ):

        return False