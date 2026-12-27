import asyncio

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.database import AsyncSessionLocal
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.models.user import User


DUMMY_HASH = hash_password(
    "nexus-dummy-password-not-an-account"
)


def public_user(user: User) -> dict:

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
    }


async def register_user(name, email, password):

    name = name.strip()
    email = email.strip().lower()

    if len(name) < 2:
        raise ValueError("Invalid name")

    password_hash = await asyncio.to_thread(
        hash_password,
        password,
    )

    async with AsyncSessionLocal() as session:

        user = User(
            name=name,
            email=email,
            password_hash=password_hash,
            role="user",
        )

        session.add(user)

        try:
            await session.commit()

        except IntegrityError as error:

            await session.rollback()

            raise ValueError(
                "Unable to register account"
            ) from error

        return public_user(user)


async def authenticate_user(email, password):

    email = email.strip().lower()

    async with AsyncSessionLocal() as session:

        result = await session.execute(
            select(User).where(
                User.email == email
            )
        )

        user = result.scalar_one_or_none()

        valid = await asyncio.to_thread(
            verify_password,
            password,
            user.password_hash if user else DUMMY_HASH,
        )

        if not user or not valid or not user.is_active:
            return None

        return {
            "access_token": create_access_token(user.id),
            "token_type": "bearer",
            "user": public_user(user),
        }
