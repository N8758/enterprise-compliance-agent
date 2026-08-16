"""
Pydantic schemas for authentication and authorization.

Used by:

    POST /auth/register
    POST /auth/login
    GET  /auth/me
    POST /auth/change-password
    PATCH /auth/users/{user_id}/role
"""

from datetime import datetime
from uuid import UUID


from pydantic import (
    Field,
    field_validator,
)

from app.schemas.common import (
    APIBaseModel,
)


# ============================================================
# CONSTANTS
# ============================================================

AUTH_ROLES = {
    "USER",
    "ANALYST",
    "REVIEWER",
    "ADMIN",
}

ACCOUNT_STATUSES = {
    "ACTIVE",
    "ENABLED",
    "DISABLED",
    "SUSPENDED",
}


# ============================================================
# REGISTER REQUEST
# ============================================================

class RegisterRequest(
    APIBaseModel
):
    """
    User registration request.

    IMPORTANT:
    Public registration should normally create only USER
    accounts. Admin role creation should be protected.
    """

    email: str = Field(
        ...,
        min_length=5,
        max_length=320,
    )

    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
    )

    full_name: str | None = Field(
        default=None,
        max_length=200,
    )

    # Keep USER as the default.
    # Your route should prevent public users from
    # registering themselves as ADMIN.
    role: str = Field(
        default="USER",
    )

    @field_validator(
        "email"
    )
    @classmethod
    def validate_email(
        cls,
        value: str,
    ) -> str:

        value = value.strip().lower()

        if not value:
            raise ValueError(
                "Email is required."
            )

        if (
            "@"
            not in value
        ):

            raise ValueError(
                "Invalid email address."
            )

        if value.startswith(
            "@"
        ) or value.endswith(
            "@"
        ):

            raise ValueError(
                "Invalid email address."
            )

        return value

    @field_validator(
        "password"
    )
    @classmethod
    def validate_password(
        cls,
        value: str,
    ) -> str:

        if not value:
            raise ValueError(
                "Password is required."
            )

        if len(value) < 8:
            raise ValueError(
                "Password must contain at least 8 characters."
            )

        if value.isspace():
            raise ValueError(
                "Password cannot contain only whitespace."
            )

        return value

    @field_validator(
        "full_name"
    )
    @classmethod
    def validate_full_name(
        cls,
        value: str | None,
    ) -> str | None:

        if value is None:
            return None

        value = value.strip()

        return value or None

    @field_validator(
        "role"
    )
    @classmethod
    def validate_role(
        cls,
        value: str,
    ) -> str:

        value = value.strip().upper()

        if value not in AUTH_ROLES:
            raise ValueError(
                "Invalid role."
            )

        return value


# ============================================================
# LOGIN REQUEST
# ============================================================

class LoginRequest(
    APIBaseModel
):
    """
    Login request.
    """

    email: str = Field(
        ...,
        min_length=5,
        max_length=320,
    )

    password: str = Field(
        ...,
        min_length=1,
        max_length=128,
    )

    @field_validator(
        "email"
    )
    @classmethod
    def normalize_email(
        cls,
        value: str,
    ) -> str:

        value = value.strip().lower()

        if not value:
            raise ValueError(
                "Email is required."
            )

        if "@" not in value:
            raise ValueError(
                "Invalid email address."
            )

        return value


# ============================================================
# TOKEN RESPONSE
# ============================================================

class TokenResponse(
    APIBaseModel
):
    """
    JWT token returned after successful login.
    """

    success: bool = True

    access_token: str

    token_type: str = "bearer"

    expires_in: int | None = None

    user: "UserResponse"


# ============================================================
# USER RESPONSE
# ============================================================

class UserResponse(
    APIBaseModel
):
    """
    Safe user representation.

    Never include:
        password
        password_hash
        JWT secret
        refresh tokens
    """

    id: UUID | None = None

    user_id: UUID | None = None

    email: str

    full_name: str | None = None

    role: str = "USER"

    status: str = "ACTIVE"

    created_at: datetime | None = None

    updated_at: datetime | None = None

    last_login_at: datetime | None = None

    @field_validator(
        "role"
    )
    @classmethod
    def validate_user_role(
        cls,
        value: str,
    ) -> str:

        value = value.strip().upper()

        if value not in AUTH_ROLES:
            raise ValueError(
                "Invalid user role."
            )

        return value

    @field_validator(
        "status"
    )
    @classmethod
    def validate_user_status(
        cls,
        value: str,
    ) -> str:

        value = value.strip().upper()

        if value not in ACCOUNT_STATUSES:
            raise ValueError(
                "Invalid account status."
            )

        return value


# ============================================================
# REGISTER RESPONSE
# ============================================================

class RegisterResponse(
    APIBaseModel
):
    """
    Registration response.
    """

    success: bool = True

    message: str = (
        "User registered successfully."
    )

    user: UserResponse


# ============================================================
# LOGIN RESPONSE
# ============================================================

class LoginResponse(
    APIBaseModel
):
    """
    Complete login response.
    """

    success: bool = True

    message: str = (
        "Login successful."
    )

    access_token: str

    token_type: str = "bearer"

    expires_in: int | None = None

    user: UserResponse


# ============================================================
# CURRENT USER RESPONSE
# ============================================================

class CurrentUserResponse(
    APIBaseModel
):
    """
    Response for GET /auth/me.
    """

    success: bool = True

    user: UserResponse


# ============================================================
# CHANGE PASSWORD REQUEST
# ============================================================

class ChangePasswordRequest(
    APIBaseModel
):
    """
    Change password request.
    """

    current_password: str = Field(
        ...,
        min_length=1,
        max_length=128,
    )

    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
    )

    @field_validator(
        "new_password"
    )
    @classmethod
    def validate_new_password(
        cls,
        value: str,
    ) -> str:

        if len(value) < 8:
            raise ValueError(
                "New password must contain at least 8 characters."
            )

        if value.isspace():
            raise ValueError(
                "Password cannot contain only whitespace."
            )

        return value


# ============================================================
# CHANGE PASSWORD RESPONSE
# ============================================================

class ChangePasswordResponse(
    APIBaseModel
):
    """
    Password change response.
    """

    success: bool = True

    message: str = (
        "Password changed successfully."
    )


# ============================================================
# ROLE UPDATE REQUEST
# ============================================================

class RoleUpdateRequest(
    APIBaseModel
):
    """
    Admin-only role update.
    """

    role: str

    @field_validator(
        "role"
    )
    @classmethod
    def validate_role(
        cls,
        value: str,
    ) -> str:

        value = value.strip().upper()

        if value not in AUTH_ROLES:
            raise ValueError(
                "Invalid role."
            )

        return value


# ============================================================
# ACCOUNT STATUS UPDATE
# ============================================================

class AccountStatusUpdateRequest(
    APIBaseModel
):
    """
    Admin-only account status update.
    """

    status: str

    @field_validator(
        "status"
    )
    @classmethod
    def validate_status(
        cls,
        value: str,
    ) -> str:

        value = value.strip().upper()

        if value not in ACCOUNT_STATUSES:
            raise ValueError(
                "Invalid account status."
            )

        return value


# ============================================================
# USER LIST RESPONSE
# ============================================================

class UserListResponse(
    APIBaseModel
):
    """
    Paginated user list.
    """

    items: list[UserResponse] = Field(
        default_factory=list
    )

    page: int = Field(
        default=1,
        ge=1,
    )

    page_size: int = Field(
        default=20,
        ge=1,
        le=100,
    )

    total: int = Field(
        default=0,
        ge=0,
    )

    total_pages: int = Field(
        default=0,
        ge=0,
    )


# ============================================================
# AUTH ERROR RESPONSE
# ============================================================

class AuthErrorResponse(
    APIBaseModel
):
    """
    Standard authentication error.
    """

    success: bool = False

    message: str

    error_code: str | None = None