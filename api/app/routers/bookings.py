from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.auth import CurrentUser, ensure_can_see_group
from app.db import SessionDep, violated_constraint
from app.errors import ApiError
from app.live import notify_seats
from app.models import Booking, Hall, Training, User, WorkoutType
from app.schemas import BookingRead, ErrorResponse, MyBooking, Participant

router = APIRouter(prefix="/api/trainings/{training_id}/bookings", tags=["Записи"])
me_router = APIRouter(prefix="/api/me", tags=["Записи"])

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Не выполнен вход"}}
NOT_FOUND = {404: {"model": ErrorResponse, "description": "Занятие не найдено"}}

BOOKING_CLOSES_BEFORE = timedelta(minutes=30)  # BR-3
CANCEL_BEFORE = timedelta(hours=3)             # BR-4


def get_training_or_404(session, training_id: int, for_update: bool = False) -> Training:
    training = session.get(Training, training_id, with_for_update=for_update)
    if training is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "Занятие не найдено", "not_found")
    return training


@router.post(
    "",
    response_model=BookingRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        **UNAUTHORIZED,
        **NOT_FOUND,
        409: {"model": ErrorResponse, "description": "Нет мест, уже записан, пересечение по времени или запись закрыта"},
    },
    summary="Записаться на занятие",
)
def book(training_id: int, user: CurrentUser, session: SessionDep):
    training = get_training_or_404(session, training_id, for_update=True)
    now = datetime.now(timezone.utc)
    if training.status != "published":
        raise ApiError(status.HTTP_409_CONFLICT, "Запись открыта только на опубликованные занятия", "booking_closed")
    if training.starts_at - now < BOOKING_CLOSES_BEFORE:
        raise ApiError(status.HTTP_409_CONFLICT, "Запись закрывается за 30 минут до начала", "booking_closed")

    # BR-5: нельзя быть записанным на два занятия, которые пересекаются по времени
    overlapping = session.scalar(
        select(func.count())
        .select_from(Booking)
        .join(Training, Training.id == Booking.training_id)
        .where(
            Booking.user_id == user.id,
            Booking.status != "cancelled",
            Training.id != training_id,
            Training.starts_at < training.ends_at,
            Training.ends_at > training.starts_at,
        )
    )
    if overlapping:
        raise ApiError(status.HTTP_409_CONFLICT, "У вас уже есть занятие в это время", "time_conflict")

    active = select(func.count()).select_from(Booking).where(
        Booking.training_id == training_id, Booking.status != "cancelled"
    )
    if session.scalar(active.where(Booking.user_id == user.id)):
        raise ApiError(status.HTTP_409_CONFLICT, "Вы уже записаны на это занятие", "already_booked")
    if session.scalar(active) >= training.capacity:
        raise ApiError(status.HTTP_409_CONFLICT, "Свободных мест нет", "no_seats")

    booking = Booking(training_id=training_id, user_id=user.id)
    session.add(booking)
    try:
        session.flush()
        notify_seats(session, training_id)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if violated_constraint(exc) == "bookings_one_active":
            raise ApiError(status.HTTP_409_CONFLICT, "Вы уже записаны на это занятие", "already_booked") from exc
        raise
    return booking


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED,
        404: {"model": ErrorResponse, "description": "Занятие или действующая запись не найдены"},
        409: {"model": ErrorResponse, "description": "Отмена возможна не позднее чем за 3 часа до начала (BR-4)"},
    },
    summary="Отменить свою запись",
)
def cancel_my_booking(training_id: int, user: CurrentUser, session: SessionDep):
    """Статус записи становится «отменена», строка не удаляется, место освобождается."""
    training = get_training_or_404(session, training_id)
    booking = session.scalar(
        select(Booking).where(
            Booking.training_id == training_id, Booking.user_id == user.id, Booking.status == "confirmed"
        )
    )
    if booking is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "Действующей записи нет", "booking_not_found")
    if training.starts_at - datetime.now(timezone.utc) < CANCEL_BEFORE:
        raise ApiError(
            status.HTTP_409_CONFLICT,
            "Отменить запись можно не позднее чем за 3 часа до начала занятия",
            "cancel_too_late",
        )
    booking.status = "cancelled"
    booking.cancelled_at = func.now()
    booking.cancelled_by = user.id
    notify_seats(session, training_id)
    session.commit()


@router.get(
    "",
    response_model=list[Participant],
    responses={
        **UNAUTHORIZED,
        **NOT_FOUND,
        403: {"model": ErrorResponse, "description": "Список видят только тренер занятия и администратор (BR-8)"},
    },
    summary="Участники занятия",
)
def list_participants(training_id: int, user: CurrentUser, session: SessionDep):
    training = get_training_or_404(session, training_id)
    ensure_can_see_group(user, training)
    rows = session.execute(
        select(Booking, User)
        .join(User, User.id == Booking.user_id)
        .where(Booking.training_id == training_id, Booking.status != "cancelled")
        .order_by(Booking.created_at)
    ).all()
    return [
        {"user_id": u.id, "full_name": u.full_name, "email": u.email, "status": b.status, "created_at": b.created_at}
        for b, u in rows
    ]


@me_router.get(
    "/bookings",
    response_model=list[MyBooking],
    responses=UNAUTHORIZED,
    summary="Мои записи",
)
def my_bookings(user: CurrentUser, session: SessionDep):
    """Действующие записи текущего клиента по возрастанию времени. Один запрос к базе, сколько бы записей ни было."""
    rows = session.execute(
        select(Booking.id, Training.id, WorkoutType.title, Training.starts_at, Hall.name)
        .select_from(Booking)
        .join(Training, Training.id == Booking.training_id)
        .join(WorkoutType, WorkoutType.id == Training.workout_type_id)
        .join(Hall, Hall.id == Training.hall_id)
        .where(Booking.user_id == user.id, Booking.status == "confirmed")
        .order_by(Training.starts_at, Booking.id)
    ).all()
    return [
        {"booking_id": b, "training_id": t, "workout_type": title, "starts_at": starts, "hall": hall}
        for b, t, title, starts, hall in rows
    ]
