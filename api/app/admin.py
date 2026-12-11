import logging
import json
import os
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI
from sqladmin import Admin, Flash, ModelView, action
from sqladmin.audit import AuditEntry, DBAuditBackend
from sqladmin.authentication import AuthenticationBackend
from sqlalchemy import func, select
from starlette.requests import Request
from starlette.responses import RedirectResponse
from wtforms import SelectField

from app.db import SessionLocal, engine
from app.live import notify_seats
from app.models import AuditLog, AuthSession, Booking, Hall, Training, User, WorkoutType
from app.security import SESSION_TTL, new_session_token, token_digest, verify_password

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-not-a-secret")

TOMSK = timezone(timedelta(hours=7))
STATUSES = [
    ("draft", "черновик"),
    ("published", "опубликовано"),
    ("cancelled", "отменено"),
    ("completed", "проведено"),
]
ROLES = [("client", "клиент"), ("trainer", "тренер"), ("admin", "администратор")]

class AdminAuth(AuthenticationBackend):
    async def login(self, request: Request) -> bool:
        form = await request.form()
        email = str(form.get("username", "")).strip().lower()
        password = str(form.get("password", ""))
        with SessionLocal() as session:
            user = session.scalars(select(User).where(func.lower(User.email) == email)).first()
            if not verify_password(user.password_hash if user else None, password):
                return False
            if not user.is_active or user.role != "admin":
                return False
            token = new_session_token()
            session.add(
                AuthSession(
                    token_hash=token_digest(token),
                    user=user,
                    expires_at=datetime.now(timezone.utc) + SESSION_TTL,
                )
            )
            session.commit()
            request.session.update({"token": token, "user_id": user.id})
        return True

    async def logout(self, request: Request) -> bool:
        token = request.session.get("token", "")
        with SessionLocal() as session:
            auth = session.scalars(select(AuthSession).where(AuthSession.token_hash == token_digest(token))).first()
            if auth is not None:
                session.delete(auth)
                session.commit()
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        token = request.session.get("token")
        if not token:
            return False
        with SessionLocal() as session:
            auth = session.scalars(
                select(AuthSession).where(
                    AuthSession.token_hash == token_digest(token),
                    AuthSession.expires_at > datetime.now(timezone.utc),
                )
            ).first()
            return auth is not None and auth.user.is_active and auth.user.role == "admin"


class TrainingAdmin(ModelView, model=Training):
    name = "Занятие"
    name_plural = "Занятия"
    icon = "fa-solid fa-calendar"
    column_list = [Training.id, Training.workout_type, Training.trainer, Training.hall, Training.starts_at, Training.status]
    column_sortable_list = [Training.id, Training.starts_at, Training.status]
    column_default_sort = [(Training.starts_at, False)]
    form_excluded_columns = [Training.created_at, Training.tags]
    form_overrides = {"status": SelectField}
    form_args = {
        "status": {"choices": STATUSES},
        "starts_at": {"display_timezone": TOMSK},
        "ends_at": {"display_timezone": TOMSK},
    }
    column_formatters = {
        Training.starts_at: lambda t, _: t.starts_at.astimezone(TOMSK).strftime("%d.%m.%Y %H:%M"),
    }
    column_labels = {
        Training.workout_type: "Вид тренировки",
        Training.trainer: "Тренер",
        Training.hall: "Зал",
        Training.starts_at: "Начало",
        Training.ends_at: "Окончание",
        Training.capacity: "Мест",
        Training.status: "Статус",
        Training.cancel_reason: "Причина отмены",
    }

    async def _set_status(
        self, request: Request, old_status: str, new_status: str, action_name: str, require_reason: bool = False
    ) -> RedirectResponse:
        pks = [pk for pk in request.query_params.get("pks", "").split(",") if pk]
        admin_id = request.session.get("user_id")
        with SessionLocal() as session:
            for pk in pks:
                training = session.get(Training, int(pk))
                if training is None or training.status != old_status:
                    continue
                if require_reason and not (training.cancel_reason or "").strip():
                    Flash.error(
                        request,
                        f"Занятие {pk}: сначала укажите причину отмены в карточке занятия",
                        "Не отменено",
                    )
                    continue
                training.status = new_status
                notify_seats(session, training.id)
                session.add(
                    AuditLog(
                        user_id=admin_id,
                        action=action_name,
                        identity=self.identity,
                        object_id=pk,
                        changes={"status": {"from": old_status, "to": new_status}},
                    )
                )
            session.commit()
        return RedirectResponse(request.url_for("admin:list", identity=self.identity), status_code=302)

    @action(name="publish", label="Опубликовать", confirmation_message="Опубликовать выбранные занятия?")
    async def publish(self, request: Request) -> RedirectResponse:
        return await self._set_status(request, "draft", "published", "publish")

    @action(name="cancel", label="Отменить", confirmation_message="Отменить выбранные занятия?")
    async def cancel(self, request: Request) -> RedirectResponse:
        return await self._set_status(request, "published", "cancelled", "cancel", require_reason=True)

class WorkoutTypeAdmin(ModelView, model=WorkoutType):
    name = "Вид тренировки"
    name_plural = "Виды тренировок"
    icon = "fa-solid fa-dumbbell"
    column_list = [WorkoutType.id, WorkoutType.title, WorkoutType.slug, WorkoutType.level]
    column_searchable_list = [WorkoutType.title]


class HallAdmin(ModelView, model=Hall):
    name = "Зал"
    name_plural = "Залы"
    icon = "fa-solid fa-door-open"
    column_list = [Hall.id, Hall.name, Hall.capacity]


class UserAdmin(ModelView, model=User):
    name = "Пользователь"
    name_plural = "Пользователи"
    icon = "fa-solid fa-user"
    can_create = False
    can_delete = False
    column_list = [User.id, User.email, User.full_name, User.role, User.is_active]
    column_searchable_list = [User.email, User.full_name]
    column_details_exclude_list = [User.password_hash]
    form_columns = [User.full_name, User.role, User.is_active]
    form_overrides = {"role": SelectField}
    form_args = {"role": {"choices": ROLES}}


class BookingAdmin(ModelView, model=Booking):
    name = "Запись"
    name_plural = "Записи"
    icon = "fa-solid fa-ticket"
    can_create = False
    can_edit = False
    column_list = [Booking.id, Booking.training, Booking.user, Booking.status, Booking.created_at]


class AuditLogAdmin(ModelView, model=AuditLog):
    name = "Запись журнала"
    name_plural = "Журнал"
    icon = "fa-solid fa-clipboard-list"
    can_create = False
    can_edit = False
    can_delete = False
    column_list = [AuditLog.created_at, AuditLog.user_id, AuditLog.action, AuditLog.identity, AuditLog.object_id, AuditLog.changes]
    column_sortable_list = [AuditLog.created_at]
    column_default_sort = [(AuditLog.created_at, True)]
    column_labels = {
        AuditLog.created_at: "Время",
        AuditLog.user_id: "Администратор (id)",
        AuditLog.action: "Действие",
        AuditLog.identity: "Раздел",
        AuditLog.object_id: "Объект",
        AuditLog.changes: "Изменения",
    }

class DBLogBackend(DBAuditBackend):
    """Действия администратора в таблицу audit_log."""

    async def get_actor(self, request: Request):
        return request.session.get("user_id")

    def build_row(self, entry: AuditEntry, actor, request: Request) -> AuditLog:
        changes = json.loads(json.dumps(entry.changes, default=str)) if entry.changes is not None else None
        return AuditLog(
            created_at=entry.timestamp,
            user_id=actor,
            action=entry.action,
            identity=entry.identity,
            object_id=entry.pk,
            changes=changes,
        )
    
def setup_admin(app: FastAPI) -> Admin:
    admin = Admin(
        app,
        engine,
        title="Запись на тренировки: администрирование",
        authentication_backend=AdminAuth(secret_key=SECRET_KEY),
        audit_backend=DBLogBackend(SessionLocal),
    )
    for view in (TrainingAdmin, WorkoutTypeAdmin, HallAdmin, UserAdmin, BookingAdmin, AuditLogAdmin):
        admin.add_view(view)
    return admin
