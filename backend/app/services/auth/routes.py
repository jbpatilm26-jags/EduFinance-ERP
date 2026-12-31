from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.auth.dependencies import (
    get_current_session,
    get_current_user,
    require_roles,
)
from app.services.auth.models import (
    User,
    UserRole,
    UserSession,
)
from app.services.auth.schemas import (
    AdminUserCreate,
    MessageResponse,
    RefreshTokenRequest,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)
from app.services.auth.service import (
    authenticate_user,
    create_session,
    create_user,
    list_users,
    refresh_session,
    revoke_session,
)

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication and Authorization"],
)

# Reusable dependency declarations

DatabaseSession = Annotated[
    Session,
    Depends(get_db),
]

CurrentSession = Annotated[
    UserSession,
    Depends(get_current_session),
]

CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]

AdminUser = Annotated[
    User,
    Depends(require_roles(UserRole.ADMIN)),
]

StaffUser = Annotated[
    User,
    Depends(
        require_roles(
            UserRole.ACCOUNTANT,
            UserRole.ADMIN,
        )
    ),
]


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
)
def register(
    data: UserRegister,
    db: DatabaseSession,
):

    return create_user(
        db,
        data,
        UserRole.STUDENT,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    data: UserLogin,
    db: DatabaseSession,
):

    user = authenticate_user(
        db,
        str(data.email),
        data.password,
    )

    return create_session(db, user)


@router.post(
    "/refresh",
    response_model=TokenResponse,
)
def refresh(
    data: RefreshTokenRequest,
    db: DatabaseSession,
):

    return refresh_session(
        db,
        data.refresh_token,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
)
def logout(
    session: CurrentSession,
    db: DatabaseSession,
):

    revoke_session(db, session)

    return {"message": "Logout successful"}


@router.get(
    "/me",
    response_model=UserResponse,
)
def me(
    current_user: CurrentUser,
):

    return current_user


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=201,
)
def admin_create_user(
    data: AdminUserCreate,
    db: DatabaseSession,
    admin: AdminUser,
):

    return create_user(
        db,
        data,
        data.role,
    )


@router.get(
    "/users",
    response_model=list[UserResponse],
)
def admin_list_users(
    db: DatabaseSession,
    admin: AdminUser,
):

    return list_users(db)


@router.get("/accountant-check")
def accountant_check(
    user: StaffUser,
):

    return {
        "message": "Staff access granted",
        "role": user.role,
    }


@router.get("/admin-check")
def admin_check(
    user: AdminUser,
):

    return {
        "message": "Administrator access granted",
        "role": user.role,
    }
