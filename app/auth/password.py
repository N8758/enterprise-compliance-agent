"""
Password hashing and verification.

Uses bcrypt through Passlib.

Responsibilities:
- Hash passwords securely.
- Verify plain passwords against password hashes.
- Never store plain-text passwords.
"""

from passlib.context import CryptContext


# ============================================================
# PASSWORD CONTEXT
# ============================================================

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
)


# ============================================================
# HASH PASSWORD
# ============================================================

def hash_password(
    password: str,
) -> str:
    """
    Hash a plain-text password.

    Args:
        password:
            Plain-text password.

    Returns:
        Secure bcrypt password hash.
    """

    if not password:
        raise ValueError(
            "Password cannot be empty."
        )

    if not isinstance(
        password,
        str,
    ):
        raise ValueError(
            "Password must be a string."
        )

    return pwd_context.hash(
        password
    )


# ============================================================
# VERIFY PASSWORD
# ============================================================

def verify_password(
    plain_password: str,
    password_hash: str,
) -> bool:
    """
    Verify a plain-text password against
    a previously generated password hash.

    Args:
        plain_password:
            Password supplied during login.

        password_hash:
            Stored bcrypt hash.

    Returns:
        True if password matches, otherwise False.
    """

    if not plain_password:
        return False

    if not password_hash:
        return False

    try:

        return pwd_context.verify(
            plain_password,
            password_hash,
        )

    except Exception:
        return False


# ============================================================
# PASSWORD HASH CHECK
# ============================================================

def needs_rehash(
    password_hash: str,
) -> bool:
    """
    Check whether an existing password hash
    should be regenerated using the current
    hashing configuration.
    """

    if not password_hash:
        return False

    try:

        return pwd_context.needs_update(
            password_hash
        )

    except Exception:
        return False


# ============================================================
# PASSWORD STRENGTH
# ============================================================

def validate_password_strength(
    password: str,
) -> tuple[bool, str]:
    """
    Perform basic password-strength validation.

    Returns:

        (True, "Password is valid")

    or:

        (False, "reason")
    """

    if not password:
        return (
            False,
            "Password is required.",
        )

    if not isinstance(
        password,
        str,
    ):
        return (
            False,
            "Password must be a string.",
        )

    if len(password) < 8:
        return (
            False,
            "Password must contain at least 8 characters.",
        )

    if len(password) > 128:
        return (
            False,
            "Password must not exceed 128 characters.",
        )

    if password.isspace():
        return (
            False,
            "Password cannot contain only whitespace.",
        )

    # --------------------------------------------------------
    # Character checks
    # --------------------------------------------------------

    has_upper = any(
        char.isupper()
        for char in password
    )

    has_lower = any(
        char.islower()
        for char in password
    )

    has_digit = any(
        char.isdigit()
        for char in password
    )

    has_special = any(
        not char.isalnum()
        for char in password
    )

    if not has_upper:
        return (
            False,
            "Password must contain at least one uppercase letter.",
        )

    if not has_lower:
        return (
            False,
            "Password must contain at least one lowercase letter.",
        )

    if not has_digit:
        return (
            False,
            "Password must contain at least one number.",
        )

    if not has_special:
        return (
            False,
            "Password must contain at least one special character.",
        )

    return (
        True,
        "Password is valid.",
    )