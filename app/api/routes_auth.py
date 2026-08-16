"""
Authentication API routes.

Endpoints:

POST /auth/register
POST /auth/login
GET  /auth/me
POST /auth/change-password
PATCH /auth/users/{user_id}/role
PATCH /auth/users/{user_id}/status

Authentication:
    JWT Bearer token

Authorization:
    RBAC through app.auth.dependencies
"""

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    status,
)

from app.auth.dependencies import (
    get_current_user,
    require_admin,
)

from app.schemas.auth import (
    RegisterRequest,
    RegisterResponse,
    LoginRequest,
    LoginResponse,
    CurrentUserResponse,
    ChangePasswordRequest,
    ChangePasswordResponse,
    RoleUpdateRequest,
    AccountStatusUpdateRequest,
    UserResponse,
)

from app.services.auth_service import (
    get_auth_service,
)


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


# ============================================================
# REGISTER
# ============================================================

@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: RegisterRequest,
):
    """
    Register a new user.

    Public registration always creates a USER account.

    ADMIN / REVIEWER / ANALYST accounts should be created or
    promoted by an administrator.
    """

    auth_service = (
        get_auth_service()
    )

    try:

        # ----------------------------------------------------
        # Security:
        # Never trust role from public registration.
        # ----------------------------------------------------

        result = (
            auth_service.register_user(
                email=request.email,
                password=request.password,
                full_name=request.full_name,
                role=request.role,
            )
        )

        return RegisterResponse(
            success=True,
            message=(
                "User registered successfully."
            ),
            user=UserResponse(
                **result["user"]
            ),
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        import traceback

        print("========== LOGIN ERROR ==========")
        print(repr(exc))
        traceback.print_exc()
        print("=================================")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to register user."
            ),
        ) from exc


# ============================================================
# LOGIN
# ============================================================

@router.post(
    "/login",
    response_model=LoginResponse,
)
def login(
    request: LoginRequest,
):
    """
    Authenticate user and return JWT access token.
    """

    auth_service = (
        get_auth_service()
    )

    try:

        result = (
            auth_service.login(
                email=request.email,
                password=request.password,
            )
        )

        return LoginResponse(
            success=True,
            message="Login successful.",
            access_token=result[
                "access_token"
            ],
            token_type=result.get(
                "token_type",
                "bearer",
            ),
            user=UserResponse(
                **result["user"]
            ),
        )

    except PermissionError as exc:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={
                "WWW-Authenticate": "Bearer"
            },
        ) from exc

    except Exception as exc:


      import traceback


      print("\n========== LOGIN ERROR ==========")
      print(f"ERROR TYPE: {type(exc).__name__}")
      print(f"ERROR: {exc}")
      traceback.print_exc()
      print("=================================\n")


      raise HTTPException(
              status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
              detail="Unable to authenticate user.",
          ) from exc
      

      
# ============================================================
# CURRENT USER
# ============================================================

@router.get(
    "/me",
    response_model=CurrentUserResponse,
)
def get_me(
    current_user=Depends(
        get_current_user
    ),
):
    """
    Return currently authenticated user.
    """

    auth_service = (
        get_auth_service()
    )

    user = auth_service.get_user(
        str(
            _get_user_id(
                current_user
            )
        )
    )

    if user is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    return CurrentUserResponse(
        success=True,
        user=UserResponse(
            **user
        ),
    )


# ============================================================
# CHANGE PASSWORD
# ============================================================

@router.post(
    "/change-password",
    response_model=ChangePasswordResponse,
)
def change_password(
    request: ChangePasswordRequest,
    current_user=Depends(
        get_current_user
    ),
):
    """
    Change password for the currently authenticated user.
    """

    auth_service = (
        get_auth_service()
    )

    user_id = _get_user_id(
        current_user
    )

    if not user_id:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found.",
        )

    try:

        auth_service.change_password(
            user_id=str(
                user_id
            ),
            current_password=(
                request.current_password
            ),
            new_password=(
                request.new_password
            ),
        )

        return ChangePasswordResponse(
            success=True,
            message=(
                "Password changed successfully."
            ),
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to change password."
            ),
        ) from exc


# ============================================================
# UPDATE ROLE
# ============================================================

@router.patch(
    "/users/{user_id}/role",
    response_model=UserResponse,
)
def update_role(
    request: RoleUpdateRequest,
    user_id: str = Path(
        ...,
        min_length=1,
        max_length=100,
    ),
    current_admin=Depends(
        require_admin
    ),
):
    """
    Update another user's role.

    ADMIN only.
    """

    auth_service = (
        get_auth_service()
    )

    try:

        result = (
            auth_service.update_role(
                user_id=user_id,
                role=request.role,
            )
        )

        return UserResponse(
            **result["user"]
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to update user role."
            ),
        ) from exc


# ============================================================
# ACTIVATE / DEACTIVATE USER
# ============================================================

@router.patch(
    "/users/{user_id}/status",
    response_model=UserResponse,
)
def update_user_status(
    request: AccountStatusUpdateRequest,
    user_id: str = Path(
        ...,
        min_length=1,
        max_length=100,
    ),
    current_admin=Depends(
        require_admin
    ),
):
    """
    Activate or deactivate a user.

    ADMIN only.
    """

    auth_service = (
        get_auth_service()
    )

    requested_status = (
        request.status.upper()
    )

    try:

        if requested_status in {
            "ACTIVE",
            "ENABLED",
        }:

            result = (
                auth_service.activate_user(
                    user_id
                )
            )

        elif requested_status in {
            "DISABLED",
            "SUSPENDED",
        }:

            result = (
                auth_service.deactivate_user(
                    user_id
                )
            )

        else:

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Unsupported account status."
                ),
            )

        return UserResponse(
            **result["user"]
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except HTTPException:
        raise

    except Exception as exc:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to update user status."
            ),
        ) from exc


# ============================================================
# HELPERS
# ============================================================

def _get_user_id(
    user,
):
    """
    Get user ID from either dictionary or SQLAlchemy object.
    """

    if user is None:
        return None

    if isinstance(
        user,
        dict,
    ):

        return user.get(
            "id",
            user.get(
                "user_id"
            ),
        )

    return getattr(
        user,
        "id",
        getattr(
            user,
            "user_id",
            None,
        ),
    )