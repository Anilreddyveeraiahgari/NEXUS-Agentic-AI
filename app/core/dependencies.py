import jwt

from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from app.core.security import decode_access_token
from app.core.database import AsyncSessionLocal
from app.models.user import User


bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None
    = Depends(bearer_scheme),
):

    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or expired authentication",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise unauthorized

    try:
        payload = decode_access_token(
            credentials.credentials
        )

        user_id = payload["sub"]

    except (jwt.InvalidTokenError, KeyError):
        raise unauthorized

    async with AsyncSessionLocal() as session:

        user = await session.get(User, user_id)

        if user is None or not user.is_active:
            raise unauthorized

        return user


async def require_admin(
    user: User = Depends(get_current_user),
):

    if user.role != "admin":

        raise HTTPException(
            status_code=403,
            detail="Administrator access required",
        )

    return user
