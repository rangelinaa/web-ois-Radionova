import math
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Request, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.auth import CurrentUser
from app.db import SessionDep, violated_constraint
from app.errors import ApiError
from app.models import AuthSession, LoginAttempt, User
from app.schemas import ChangePasswordRequest, ErrorResponse, LoginRequest, RegisterRequest, UserRead
from app.security import (
    COOKIE_SECURE,
    SESSION_COOKIE,
    SESSION_TTL,
    hash_password,
    new_session_token,
    token_digest,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Вход"])

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Не выполнен вход"}}

MAX_FAILED_ATTEMPTS = 5
ATTEMPTS_WINDOW = timedelta(minutes=15)


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "Email уже зарегистрирован"}},
    summary="Регистрация клиента",
)
def register(payload: RegisterRequest, session: SessionDep):
    user = User(email=payload.email, full_name=payload.full_name, password_hash=hash_password(payload.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if violated_constraint(exc) == "users_email_key":
            raise ApiError(status.HTTP_409_CONFLICT, "Этот email уже зарегистрирован", "email_taken") from exc
        raise
    return user


def check_login_not_blocked(session: SessionDep, email: str) -> None:
    """Не больше 5 неудачных попыток для одного email за 15 минут (по таблице login_attempts)."""
    now = datetime.now(timezone.utc)
    recent = (LoginAttempt.email == email, LoginAttempt.attempted_at > now - ATTEMPTS_WINDOW)
    if session.scalar(select(func.count()).select_from(LoginAttempt).where(*recent)) < MAX_FAILED_ATTEMPTS:
        return
    oldest = session.scalar(select(func.min(LoginAttempt.attempted_at)).where(*recent))
    minutes = max(1, math.ceil((oldest + ATTEMPTS_WINDOW - now).total_seconds() / 60))
    raise ApiError(
        status.HTTP_429_TOO_MANY_REQUESTS,
        f"Слишком много попыток, попробуйте через {minutes} мин.",
        "too_many_attempts",
    )


@router.post(
    "/login",
    response_model=UserRead,
    responses={
        401: {"model": ErrorResponse, "description": "Неверный email или пароль"},
        429: {"model": ErrorResponse, "description": "Больше 5 неудачных попыток за 15 минут"},
    },
    summary="Вход",
)
def login(payload: LoginRequest, response: Response, session: SessionDep):
    email = payload.email.strip().lower()
    check_login_not_blocked(session, email)

    user = session.scalars(select(User).where(func.lower(User.email) == email)).first()
    if not verify_password(user.password_hash if user else None, payload.password) or not user.is_active:
        session.add(LoginAttempt(email=email))
        session.commit()
        raise ApiError(status.HTTP_401_UNAUTHORIZED, "Неверный email или пароль", "invalid_credentials")

    token = new_session_token()
    session.add(AuthSession(token_hash=token_digest(token), user=user, expires_at=datetime.now(timezone.utc) + SESSION_TTL))
    session.commit()
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
    )
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, responses=UNAUTHORIZED, summary="Выход")
def logout(request: Request, response: Response, user: CurrentUser, session: SessionDep):
    token = request.cookies.get(SESSION_COOKIE, "")
    session.execute(delete(AuthSession).where(AuthSession.token_hash == token_digest(token)))
    session.commit()
    response.delete_cookie(SESSION_COOKIE, httponly=True, secure=COOKIE_SECURE, samesite="lax")


@router.post(
    "/password",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED,
        400: {"model": ErrorResponse, "description": "Старый пароль неверен"},
    },
    summary="Смена пароля",
)
def change_password(payload: ChangePasswordRequest, request: Request, user: CurrentUser, session: SessionDep):
    """Меняет пароль (новый от 15 символов, хранится хешем Argon2) и завершает все остальные сессии пользователя."""
    if not verify_password(user.password_hash, payload.old_password):
        raise ApiError(status.HTTP_400_BAD_REQUEST, "Старый пароль неверен", "wrong_password")
    user.password_hash = hash_password(payload.new_password)
    current = token_digest(request.cookies.get(SESSION_COOKIE, ""))
    session.execute(delete(AuthSession).where(AuthSession.user_id == user.id, AuthSession.token_hash != current))
    session.commit()


@router.get("/me", response_model=UserRead, responses=UNAUTHORIZED, summary="Кто я")
def me(user: CurrentUser):
    return user
