"""
Authentication service for the Enterprise Compliance Agent.

Responsibilities:
- User registration
- Password hashing
- User authentication
- JWT access-token creation
- User lookup
- Role validation
- Account status checks
"""

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.auth.password import (
    hash_password,
    verify_password,
)

from app.auth.jwt import (
    create_access_token,
)

from app.db.repositories.user_repository import (
    UserRepository,
)

from app.db.session import SessionLocal


# ============================================================
# CONSTANTS
# ============================================================

DEFAULT_ROLE = "analyst"

ALLOWED_ROLES = {
    "admin",
    "analyst",
    "reviewer",
}


# ============================================================
# AUTH SERVICE
# ============================================================

class AuthService:
    """
    Application service responsible for authentication
    and user-management operations.
    """

    def __init__(
        self,
        db: Session | None = None,
        user_repository: UserRepository | None = None,
    ) -> None:

        self._owns_db = db is None

        self.db = db or SessionLocal()

        self.user_repository = (
            user_repository
            if user_repository is not None
            else UserRepository(self.db)
        )

    # ========================================================
    # CLOSE
    # ========================================================

    def close(self) -> None:
        """
        Close the database session when this service owns it.
        """

        if self._owns_db and self.db is not None:
            self.db.close()

    # ========================================================
    # REGISTER USER
    # ========================================================

    def register_user(
        self,
        email: str,
        password: str,
        full_name: str | None = None,
        role: str = DEFAULT_ROLE,
    ) -> dict[str, Any]:

        email = self._normalize_email(email)

        self._validate_password(password)

        role = self._normalize_role(role)

        existing_user = self._find_by_email(email)

        if existing_user is not None:
            raise ValueError(
                "A user with this email already exists."
            )

        password_hash = hash_password(password)

        # Your User model requires username.
        username = self._build_username(
            email=email,
            full_name=full_name,
        )

        # Make sure username is unique.
        username = self._ensure_unique_username(
            username
        )

        user = self.user_repository.create_user(
            username=username,
            email=email,
            password_hash=password_hash,
            role=role,
        )

        return {
            "success": True,
            "message": "User registered successfully.",
            "user": self._safe_user(user),
        }

    # ========================================================
    # LOGIN
    # ========================================================

    def login(
        self,
        email: str,
        password: str,
    ) -> dict[str, Any]:

        email = self._normalize_email(email)

        if not password:
            raise ValueError(
                "Password is required."
            )

        user = self._find_by_email(email)

        if user is None:
            raise ValueError(
                "Invalid email or password."
            )

        # Your model uses is_active, not status.
        if not self._is_active_user(user):
            raise PermissionError(
                "User account is not active."
            )

        password_hash = self._get_value(
            user,
            "password_hash",
        )

        if not password_hash:
            raise ValueError(
                "User authentication data is invalid."
            )

        if not verify_password(
            password,
            password_hash,
        ):
            raise ValueError(
                "Invalid email or password."
            )

        user_id = str(
            self._get_value(
                user,
                "id",
                "",
            )
        )

        role = str(
            self._get_value(
                user,
                "role",
                DEFAULT_ROLE,
            )
        ).lower()

        token_data = {
            "sub": user_id,
            "email": email,
            "role": role,
        }

        access_token = create_access_token(
            token_data
        )

        return {
            "success": True,
            "message": "Login successful.",
            "access_token": access_token,
            "token_type": "bearer",
            "user": self._safe_user(user),
        }

    # ========================================================
    # GET USER
    # ========================================================

    def get_user(
        self,
        user_id: str,
    ) -> dict[str, Any] | None:

        if not user_id:
            raise ValueError(
                "User ID is required."
            )

        user = self._find_by_id(user_id)

        if user is None:
            return None

        return self._safe_user(user)

    # ========================================================
    # GET USER BY EMAIL
    # ========================================================

    def get_user_by_email(
        self,
        email: str,
    ) -> dict[str, Any] | None:

        email = self._normalize_email(email)

        user = self._find_by_email(email)

        if user is None:
            return None

        return self._safe_user(user)

    # ========================================================
    # CHANGE PASSWORD
    # ========================================================

    def change_password(
        self,
        user_id: str,
        current_password: str,
        new_password: str,
    ) -> dict[str, Any]:

        if not user_id:
            raise ValueError(
                "User ID is required."
            )

        if not current_password:
            raise ValueError(
                "Current password is required."
            )

        self._validate_password(new_password)

        user = self._find_by_id(user_id)

        if user is None:
            raise ValueError(
                "User not found."
            )

        password_hash = self._get_value(
            user,
            "password_hash",
        )

        if not password_hash:
            raise ValueError(
                "User authentication data is invalid."
            )

        if not verify_password(
            current_password,
            password_hash,
        ):
            raise ValueError(
                "Current password is incorrect."
            )

        if verify_password(
            new_password,
            password_hash,
        ):
            raise ValueError(
                "New password must be different from the current password."
            )

        new_password_hash = hash_password(
            new_password
        )

        updated_user = (
            self.user_repository.update_password(
                user,
                new_password_hash,
            )
        )

        return {
            "success": True,
            "message": "Password changed successfully.",
            "user": self._safe_user(updated_user),
        }

    # ========================================================
    # UPDATE ROLE
    # ========================================================

    def update_role(
        self,
        user_id: str,
        role: str,
    ) -> dict[str, Any]:

        role = self._normalize_role(role)

        user = self._find_by_id(user_id)

        if user is None:
            raise ValueError(
                "User not found."
            )

        updated_user = (
            self.user_repository.update_user(
                user_id=user_id,
                role=role,
            )
        )

        return {
            "success": True,
            "message": "User role updated successfully.",
            "user": self._safe_user(updated_user),
        }

    # ========================================================
    # DEACTIVATE USER
    # ========================================================

    def deactivate_user(
        self,
        user_id: str,
    ) -> dict[str, Any]:

        user = self._find_by_id(user_id)

        if user is None:
            raise ValueError(
                "User not found."
            )

        updated_user = (
            self.user_repository.update_user(
                user_id=user_id,
                is_active=False,
            )
        )

        return {
            "success": True,
            "message": "User account deactivated.",
            "user": self._safe_user(updated_user),
        }

    # ========================================================
    # ACTIVATE USER
    # ========================================================

    def activate_user(
        self,
        user_id: str,
    ) -> dict[str, Any]:

        user = self._find_by_id(user_id)

        if user is None:
            raise ValueError(
                "User not found."
            )

        updated_user = (
            self.user_repository.update_user(
                user_id=user_id,
                is_active=True,
            )
        )

        return {
            "success": True,
            "message": "User account activated.",
            "user": self._safe_user(updated_user),
        }

    # ========================================================
    # CHECK ROLE
    # ========================================================

    def has_role(
        self,
        user: Any,
        required_role: str,
    ) -> bool:

        if not user:
            return False

        user_role = str(
            self._get_value(
                user,
                "role",
                "",
            )
        ).lower()

        required_role = str(
            required_role
        ).lower()

        return user_role == required_role

    # ========================================================
    # CHECK ADMIN
    # ========================================================

    def is_admin(
        self,
        user: Any,
    ) -> bool:

        return self.has_role(
            user,
            "admin",
        )

    # ========================================================
    # CHECK ACTIVE
    # ========================================================

    def is_active(
        self,
        user: Any,
    ) -> bool:

        return self._is_active_user(user)

    # ========================================================
    # FIND BY EMAIL
    # ========================================================

    def _find_by_email(
        self,
        email: str,
    ) -> Any | None:

        return self.user_repository.get_by_email(
            email
        )

    # ========================================================
    # FIND BY ID
    # ========================================================

    def _find_by_id(
        self,
        user_id: str,
    ) -> Any | None:

        return self.user_repository.get_by_id(
            user_id
        )

    # ========================================================
    # ACTIVE USER
    # ========================================================

    @staticmethod
    def _is_active_user(
        user: Any,
    ) -> bool:

        if user is None:
            return False

        return bool(
            AuthService._get_value(
                user,
                "is_active",
                False,
            )
        )

    # ========================================================
    # SAFE USER
    # ========================================================

    @staticmethod
    def _safe_user(
        user: Any,
    ) -> dict[str, Any]:

        if user is None:
            return {}

        if isinstance(user, dict):

            data = dict(user)

        elif hasattr(user, "to_dict"):

            data = user.to_dict()

        else:

            data = {
                key: value
                for key, value in user.__dict__.items()
                if not key.startswith("_")
            }

        sensitive_fields = {
            "password",
            "password_hash",
            "hashed_password",
            "secret",
            "refresh_token",
            "access_token",
            "token",
        }

        for field in sensitive_fields:
            data.pop(field, None)

        return data

    # ========================================================
    # EMAIL NORMALIZATION
    # ========================================================

    @staticmethod
    def _normalize_email(
        email: str,
    ) -> str:

        if email is None:
            raise ValueError(
                "Email is required."
            )

        if not isinstance(email, str):
            raise ValueError(
                "Email must be a string."
            )

        email = email.strip().lower()

        if not email:
            raise ValueError(
                "Email is required."
            )

        if (
            "@" not in email
            or email.startswith("@")
            or email.endswith("@")
        ):
            raise ValueError(
                "Invalid email address."
            )

        if len(email) > 320:
            raise ValueError(
                "Email address is too long."
            )

        return email

    # ========================================================
    # PASSWORD VALIDATION
    # ========================================================

    @staticmethod
    def _validate_password(
        password: str,
    ) -> None:

        if password is None:
            raise ValueError(
                "Password is required."
            )

        if not isinstance(password, str):
            raise ValueError(
                "Password must be a string."
            )

        if len(password) < 8:
            raise ValueError(
                "Password must contain at least 8 characters."
            )

        if len(password) > 128:
            raise ValueError(
                "Password must not exceed 128 characters."
            )

        if password.isspace():
            raise ValueError(
                "Password cannot contain only whitespace."
            )

    # ========================================================
    # ROLE NORMALIZATION
    # ========================================================

    @staticmethod
    def _normalize_role(
        role: str,
    ) -> str:

        if not role:
            return DEFAULT_ROLE

        role = str(role).strip().lower()

        if role not in ALLOWED_ROLES:
            raise ValueError(
                "Invalid role. Allowed roles: "
                + ", ".join(
                    sorted(ALLOWED_ROLES)
                )
            )

        return role

    # ========================================================
    # BUILD USERNAME
    # ========================================================

    @staticmethod
    def _build_username(
        email: str,
        full_name: str | None = None,
    ) -> str:

        if full_name:
            username = full_name.strip()

            if username:
                username = username.replace(
                    " ",
                    "_",
                )

                return username[:100]

        username = email.split("@")[0]

        return username[:100]

    # ========================================================
    # UNIQUE USERNAME
    # ========================================================

    def _ensure_unique_username(
        self,
        username: str,
    ) -> str:

        original = username
        counter = 1

        while (
            self.user_repository.get_by_username(
                username
            )
            is not None
        ):

            suffix = f"_{counter}"

            username = (
                original[: 100 - len(suffix)]
                + suffix
            )

            counter += 1

        return username

    # ========================================================
    # GET VALUE
    # ========================================================

    @staticmethod
    def _get_value(
        obj: Any,
        key: str,
        default: Any = None,
    ) -> Any:

        if obj is None:
            return default

        if isinstance(obj, dict):
            return obj.get(
                key,
                default,
            )

        return getattr(
            obj,
            key,
            default,
        )


# ============================================================
# SHARED SERVICE
# ============================================================

_auth_service: AuthService | None = None


def get_auth_service() -> AuthService:
    """
    Return a shared AuthService instance.
    """

    global _auth_service

    if _auth_service is None:
        _auth_service = AuthService()

    return _auth_service


# ============================================================
# CONVENIENCE FUNCTIONS
# ============================================================

def register_user(
    email: str,
    password: str,
    full_name: str | None = None,
    role: str = DEFAULT_ROLE,
) -> dict[str, Any]:

    return get_auth_service().register_user(
        email=email,
        password=password,
        full_name=full_name,
        role=role,
    )


def login_user(
    email: str,
    password: str,
) -> dict[str, Any]:

    return get_auth_service().login(
        email=email,
        password=password,
    )