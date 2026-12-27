import asyncio
from getpass import getpass

from pydantic import EmailStr, TypeAdapter
from sqlalchemy import select

from app.core.database import (
    init_db,
    close_db,
    AsyncSessionLocal,
)

from app.core.security import hash_password
from app.models.user import User


async def main():

    await init_db()

    try:

        name = input("Admin name: ").strip()

        email = str(
            TypeAdapter(EmailStr).validate_python(
                input("Admin email: ").strip()
            )
        ).lower()

        password = getpass("Admin password: ")
        confirm = getpass("Confirm password: ")

        if len(name) < 2 or len(name) > 100:
            print("Invalid name")
            return

        if password != confirm:
            print("Passwords do not match")
            return

        if not 12 <= len(password) <= 128:
            print("Use a password of 12-128 characters")
            return

        async with AsyncSessionLocal() as session:

            result = await session.execute(
                select(User).where(User.email == email)
            )

            if result.scalar_one_or_none():

                print("Account already exists")
                return

            user = User(
                name=name,
                email=email,
                password_hash=hash_password(password),
                role="admin",
            )

            session.add(user)

            await session.commit()

            print("Administrator created successfully")

    finally:

        await close_db()


if __name__ == "__main__":
    asyncio.run(main())
