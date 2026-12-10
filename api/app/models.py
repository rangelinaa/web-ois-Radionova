from datetime import datetime

from sqlalchemy import CheckConstraint, Column, ForeignKey, Identity, Index, Integer, Table, func, text
from sqlalchemy.dialects.postgresql import JSONB, ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


training_tags = Table(
    "training_tags",
    Base.metadata,
    Column("training_id", ForeignKey("trainings.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('client', 'trainer', 'admin')", name="role_check"),
        Index("users_email_key", func.lower(text("email")), unique=True),
    )

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    email: Mapped[str]
    full_name: Mapped[str]
    password_hash: Mapped[str]
    role: Mapped[str] = mapped_column(server_default="client")
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}>"


class Hall(Base):
    __tablename__ = "halls"
    __table_args__ = (CheckConstraint("capacity > 0", name="capacity_check"),)

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    capacity: Mapped[int] = mapped_column(Integer)

    def __str__(self) -> str:
        return self.name


class WorkoutType(Base):
    __tablename__ = "workout_types"
    __table_args__ = (
        CheckConstraint("level IN ('beginner', 'any', 'advanced')", name="level_check"),
    )

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    title: Mapped[str] = mapped_column(unique=True)
    slug: Mapped[str] = mapped_column(unique=True)
    description: Mapped[str] = mapped_column(server_default="")
    level: Mapped[str] = mapped_column(server_default="any")

    def __str__(self) -> str:
        return self.title


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)

    trainings: Mapped[list["Training"]] = relationship(secondary=training_tags, back_populates="tags")

    def __str__(self) -> str:
        return self.name


class Training(Base):
    __tablename__ = "trainings"
    __table_args__ = (
        CheckConstraint("capacity > 0", name="capacity_check"),
        CheckConstraint(
            "status IN ('draft', 'published', 'cancelled', 'completed')", name="status_check"
        ),
        CheckConstraint("ends_at > starts_at", name="time_order"),
        # BR-6: зал и тренер не ведут два занятия одновременно (отменённые не считаются)
        ExcludeConstraint(
            ("hall_id", "="),
            (func.tstzrange(text("starts_at"), text("ends_at")), "&&"),
            name="trainings_hall_no_overlap",
            using="gist",
            where=text("status <> 'cancelled'"),
        ),
        ExcludeConstraint(
            ("trainer_id", "="),
            (func.tstzrange(text("starts_at"), text("ends_at")), "&&"),
            name="trainings_trainer_no_overlap",
            using="gist",
            where=text("status <> 'cancelled'"),
        ),
    )

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    workout_type_id: Mapped[int] = mapped_column(ForeignKey("workout_types.id"), index=True)
    trainer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    hall_id: Mapped[int] = mapped_column(ForeignKey("halls.id"))
    starts_at: Mapped[datetime] = mapped_column(index=True)
    ends_at: Mapped[datetime]
    capacity: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(server_default="draft")
    cancel_reason: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    workout_type: Mapped[WorkoutType] = relationship()
    trainer: Mapped[User] = relationship()
    hall: Mapped[Hall] = relationship()
    tags: Mapped[list[Tag]] = relationship(secondary=training_tags, back_populates="trainings")

    def __str__(self) -> str:
        return f"{self.workout_type.title}, {self.starts_at:%d.%m.%Y %H:%M}"


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint(
            "status IN ('confirmed', 'cancelled', 'attended', 'missed')", name="status_check"
        ),
        # BR-2: одна действующая запись клиента на занятие;
        Index(
            "bookings_one_active",
            "training_id",
            "user_id",
            unique=True,
            postgresql_where=text("status IN ('confirmed', 'attended', 'missed')"),
        ),
    )

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    training_id: Mapped[int] = mapped_column(ForeignKey("trainings.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(server_default="confirmed")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    cancelled_at: Mapped[datetime | None]
    cancelled_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    training: Mapped[Training] = relationship()
    user: Mapped[User] = relationship(foreign_keys=[user_id])


class AuthSession(Base):
    __tablename__ = "session"

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    token_hash: Mapped[str] = mapped_column(unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    expires_at: Mapped[datetime]

    user: Mapped[User] = relationship()


class LoginAttempt(Base):
    """Неудачная попытка входа (не больше 5 за 15 минут на email)."""

    __tablename__ = "login_attempts"
    __table_args__ = (Index("login_attempts_email_time_idx", "email", "attempted_at"),)

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    email: Mapped[str]
    attempted_at: Mapped[datetime] = mapped_column(server_default=func.now())


class AuditLog(Base):
    """Журнал действий администраторов."""

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    action: Mapped[str]
    identity: Mapped[str]
    object_id: Mapped[str | None]
    changes: Mapped[dict | None] = mapped_column(JSONB)
