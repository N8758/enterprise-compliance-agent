from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import User


class UserRepository:
    """
    Database operations related to users.
    """

    def __init__(self, db: Session):
        self.db = db

    def create_user(
        self,
        username: str,
        email: str,
        password_hash: str,
        role: str = "analyst",
    ) -> User:
        """
        Create and persist a new user.
        """

        user = User(
            username=username,
            email=email,
            password_hash=password_hash,
            role=role.lower(),
            is_active=True,
        )

        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        return user

    def get_by_id(
        self,
        user_id: UUID | str,
    ) -> Optional[User]:
        """
        Get a user by UUID.
        """

        try:
            if isinstance(user_id, str):
                user_id = UUID(user_id)
        except ValueError:
            return None

        statement = select(User).where(
            User.id == user_id
        )

        return self.db.execute(
            statement
        ).scalar_one_or_none()

    def get_by_email(
        self,
        email: str,
    ) -> Optional[User]:
        """
        Get a user by email address.
        """

        statement = select(User).where(
            User.email == email.lower().strip()
        )

        return self.db.execute(
            statement
        ).scalar_one_or_none()

    def get_by_username(
        self,
        username: str,
    ) -> Optional[User]:
        """
        Get a user by username.
        """

        statement = select(User).where(
            User.username == username
        )

        return self.db.execute(
            statement
        ).scalar_one_or_none()

    def get_all_users(self) -> list[User]:
        """
        Return all users.
        """

        statement = select(User).order_by(
            User.created_at.desc()
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    def get_active_users(self) -> list[User]:
        """
        Return only active users.
        """

        statement = (
            select(User)
            .where(
                User.is_active.is_(True)
            )
            .order_by(
                User.created_at.desc()
            )
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    def update_user(
        self,
        user_id: UUID | str,
        username: Optional[str] = None,
        email: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
        password_hash: Optional[str] = None,
    ) -> Optional[User]:
        """
        Update user information.
        """

        user = self.get_by_id(user_id)

        if user is None:
            return None

        if username is not None:
            user.username = username

        if email is not None:
            user.email = email.lower().strip()

        if role is not None:
            user.role = role.lower()

        if is_active is not None:
            user.is_active = is_active

        if password_hash is not None:
            user.password_hash = password_hash

        self.db.commit()
        self.db.refresh(user)

        return user

    def update_password(
        self,
        user: User,
        password_hash: str,
    ) -> User:
        """
        Update a user's password hash.
        """

        user.password_hash = password_hash

        self.db.commit()
        self.db.refresh(user)

        return user

    def deactivate_user(
        self,
        user: User,
    ) -> User:
        """
        Deactivate a user.
        """

        user.is_active = False

        self.db.commit()
        self.db.refresh(user)

        return user

    def activate_user(
        self,
        user: User,
    ) -> User:
        """
        Activate a user.
        """

        user.is_active = True

        self.db.commit()
        self.db.refresh(user)

        return user

    def delete_user(
        self,
        user: User,
    ) -> None:
        """
        Permanently delete a user.
        """

        self.db.delete(user)
        self.db.commit()