from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, Request, status
from sqlalchemy import select

from app.db import SessionDep
from app.errors import ApiError
from app.models import AuthSession, Training, User
from app.security import SESSION_COOKIE, token_digest


def find_user(request: Request, session: SessionDep) -> User | None:
    """Пользователь по cookie сессии или None."""
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        auth = session.scalars(
            select(AuthSession).where(
                AuthSession.token_hash == token_digest(token),
                AuthSession.expires_at > datetime.now(timezone.utc),
            )
        ).first()
        if auth is not None and auth.user.is_active:
            return auth.user
    return None


def get_current_user(request: Request, session: SessionDep) -> User:
    user = find_user(request, session)
    if user is None:
        raise ApiError(status.HTTP_401_UNAUTHORIZED, "Нужно войти в систему", "unauthorized")
    return user


def get_optional_user(request: Request, session: SessionDep) -> User | None:
    """Как get_current_user, но без 401: для страниц, открытых всем."""
    return find_user(request, session)


CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]


def ensure_admin(user: User) -> None:
    if user.role != "admin":
        raise ApiError(status.HTTP_403_FORBIDDEN, "Это действие доступно только администратору", "forbidden")


def ensure_can_see_group(user: User, training: Training) -> None:
    """BR-8: список группы видят тренер этого занятия и администратор."""
    if user.role == "admin" or (user.role == "trainer" and training.trainer_id == user.id):
        return
    raise ApiError(status.HTTP_403_FORBIDDEN, "Список группы видит только тренер занятия и администратор", "forbidden")


def can_see_unpublished(user: User | None, training: Training) -> bool:
    """BR-9: черновик видят тренер этого занятия и администратор."""
    if user is None:
        return False
    return user.role == "admin" or (user.role == "trainer" and training.trainer_id == user.id)
