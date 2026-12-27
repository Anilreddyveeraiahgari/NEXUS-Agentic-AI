from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from app.models.auth import (
    RegisterRequest,
    LoginRequest,
    UserResponse,
    TokenResponse,
)

from app.services.auth_service import (
    register_user,
    authenticate_user,
    public_user,
)

from app.core.dependencies import get_current_user
from app.models.user import User


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
)
async def register(request: RegisterRequest):

    try:

        return await register_user(
            request.name,
            request.email,
            request.password,
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error


@router.post(
    "/login",
    response_model=TokenResponse,
)
async def login(request: LoginRequest):

    result = await authenticate_user(
        request.email,
        request.password,
    )

    if result is None:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    return result


@router.get(
    "/me",
    response_model=UserResponse,
)
async def me(
    user: User = Depends(get_current_user),
):

    return public_user(user)
