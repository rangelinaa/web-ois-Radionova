from datetime import date, datetime, time, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import SessionDep, violated_constraint
from app.errors import ApiError
from app.models import Booking, Hall, Training, User, WorkoutType
from app.schemas import (
    ErrorResponse,
    TrainingCreate,
    TrainingPage,
    TrainingRead,
    TrainingUpdate,
)

router = APIRouter(prefix="/api/trainings", tags=["Занятия"])

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Занятие не найдено"}}
CONFLICT = {409: {"model": ErrorResponse, "description": "Нарушено бизнес-правило (BR-6, BR-7)"}}

TOMSK = timezone(timedelta(hours=7))
CANCEL_BEFORE = timedelta(hours=3)

CONSTRAINT_ERRORS = {
    "trainings_hall_no_overlap": ("Зал только что заняли на это время", "hall_busy"),
    "trainings_trainer_no_overlap": ("Тренер только что занят на это время", "trainer_busy"),
}


def seats_taken():
    """Число действующих записей занятия: подзапрос внутри основного SELECT."""
    return (
        select(func.count(Booking.id))
        .where(Booking.training_id == Training.id, Booking.status != "cancelled")
        .correlate(Training)
        .scalar_subquery()
    )


def to_read(training: Training, taken: int) -> dict:
    data = {name: getattr(training, name) for name in TrainingRead.model_fields if name != "free_seats"}
    return {**data, "free_seats": training.capacity - taken}


def get_with_taken_or_404(session: Session, training_id: int) -> tuple[Training, int]:
    row = session.execute(
        select(Training, seats_taken().label("taken")).where(Training.id == training_id)
    ).first()
    if row is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "Занятие не найдено", "not_found")
    return row.Training, row.taken


def read_one(session: Session, training_id: int) -> dict:
    training, taken = get_with_taken_or_404(session, training_id)
    return to_read(training, taken)


def check_business_rules(session: Session, data: dict, training_id: int | None = None) -> None:
    if session.get(WorkoutType, data["workout_type_id"]) is None:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"Вида тренировки {data['workout_type_id']} нет", "unknown_workout_type"
        )
    trainer = session.get(User, data["trainer_id"])
    if trainer is None or trainer.role != "trainer":
        raise ApiError(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Тренера {data['trainer_id']} нет", "unknown_trainer")
    hall = session.get(Hall, data["hall_id"])
    if hall is None:
        raise ApiError(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Зала {data['hall_id']} нет", "unknown_hall")

    if data["capacity"] > hall.capacity:
        raise ApiError(
            status.HTTP_409_CONFLICT,
            f"Зал «{hall.name}» вмещает {hall.capacity} человек, а указано {data['capacity']}",
            "capacity_too_big",
        )

    overlap = [
        Training.status != "cancelled",
        Training.starts_at < data["ends_at"],
        Training.ends_at > data["starts_at"],
    ]
    if training_id is not None:
        overlap.append(Training.id != training_id)
    for column, key, label, code in (
        (Training.hall_id, "hall_id", f"Зал «{hall.name}»", "hall_busy"),
        (Training.trainer_id, "trainer_id", f"Тренер {trainer.full_name}", "trainer_busy"),
    ):
        other = session.scalars(select(Training).where(column == data[key], *overlap).limit(1)).first()
        if other is not None:
            start = other.starts_at.astimezone(TOMSK)
            end = other.ends_at.astimezone(TOMSK)
            raise ApiError(
                status.HTTP_409_CONFLICT,
                f"{label} занят: {other.workout_type.title}, {start:%d.%m %H:%M}–{end:%H:%M}",
                code,
            )


def commit_or_409(session: Session) -> None:
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        found = CONSTRAINT_ERRORS.get(violated_constraint(exc))
        if found is not None:
            raise ApiError(status.HTTP_409_CONFLICT, *found) from exc
        raise


@router.get("", response_model=TrainingPage, summary="Расписание")
def list_trainings(
    session: SessionDep,
    workout_type_id: Annotated[int | None, Query(description="Только этот вид тренировки")] = None,
    hall_id: Annotated[int | None, Query(description="Только занятия в этом зале")] = None,
    date_from: Annotated[date | None, Query(description="Начиная с даты, включительно")] = None,
    date_to: Annotated[date | None, Query(description="По дату, включительно")] = None,
    page: Annotated[int, Query(ge=1, description="Номер страницы")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Занятий на странице")] = 20,
):
    """Опубликованные занятия по возрастанию времени начала, с числом свободных мест."""
    conds = [Training.status == "published"]
    if workout_type_id is not None:
        conds.append(Training.workout_type_id == workout_type_id)
    if hall_id is not None:
        conds.append(Training.hall_id == hall_id)
    if date_from is not None:
        conds.append(Training.starts_at >= datetime.combine(date_from, time.min, TOMSK))
    if date_to is not None:
        next_day = date_to + timedelta(days=1)
        conds.append(Training.starts_at < datetime.combine(next_day, time.min, TOMSK))

    total = session.scalar(select(func.count()).select_from(Training).where(*conds))
    rows = session.execute(
        select(Training, seats_taken().label("taken"))
        .where(*conds)
        .order_by(Training.starts_at, Training.id)
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    items = [to_read(row.Training, row.taken) for row in rows]
    return {"items": items, "total": total, "page": page, "size": size}


@router.get("/{training_id}", response_model=TrainingRead, responses=NOT_FOUND, summary="Одно занятие")
def get_training(training_id: int, session: SessionDep):
    return read_one(session, training_id)


@router.post(
    "",
    response_model=TrainingRead,
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT,
    summary="Создать занятие",
)
def create_training(payload: TrainingCreate, session: SessionDep):
    """Новое занятие получает статус «черновик». Проверяются BR-6 и BR-7."""
    data = payload.model_dump()
    check_business_rules(session, data)
    training = Training(**data)
    session.add(training)
    commit_or_409(session)
    return read_one(session, training.id)


@router.patch(
    "/{training_id}",
    response_model=TrainingRead,
    responses={**NOT_FOUND, **CONFLICT},
    summary="Изменить занятие",
)
def update_training(training_id: int, payload: TrainingUpdate, session: SessionDep):
    """Меняет только переданные поля."""
    training, taken = get_with_taken_or_404(session, training_id)
    if training.status in ("cancelled", "completed"):
        raise ApiError(status.HTTP_409_CONFLICT, "Отменённое или проведённое занятие менять нельзя", "wrong_status")
    current = {name: getattr(training, name) for name in TrainingCreate.model_fields}
    merged = {**current, **payload.model_dump(exclude_unset=True)}
    try:
        checked = TrainingCreate.model_validate(merged).model_dump()
    except ValidationError as exc:
        errors = exc.errors(include_url=False, include_context=False, include_input=False)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, errors) from exc
    check_business_rules(session, checked, training_id=training_id)
    if checked["capacity"] < taken:
        raise ApiError(
            status.HTTP_409_CONFLICT, f"Действующих записей уже {taken}, вместимость не может быть меньше", "capacity_too_low"
        )
    for name, value in checked.items():
        setattr(training, name, value)
    commit_or_409(session)
    return read_one(session, training_id)


@router.delete(
    "/{training_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=NOT_FOUND,
    summary="Удалить занятие",
)
def delete_training(training_id: int, session: SessionDep):
    training = session.get(Training, training_id)
    if training is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "Занятие не найдено", "not_found")
    session.delete(training)
    session.commit()


@router.delete(
    "/{training_id}/bookings/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        404: {"model": ErrorResponse, "description": "Занятие или действующая запись не найдены"},
        409: {"model": ErrorResponse, "description": "Отмена возможна не позднее чем за 3 часа до начала (BR-4)"},
    },
    summary="Отменить запись клиента",
)
def cancel_booking(training_id: int, user_id: int, session: SessionDep):
    """Отменяет действующую запись: статус становится «отменена».
    Если занятие уже началось или до начала меньше 3 часов, вернётся 409.
    """
    training = session.get(Training, training_id)
    if training is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "Занятие не найдено", "not_found")
    booking = session.scalar(
        select(Booking).where(
            Booking.training_id == training_id, Booking.user_id == user_id, Booking.status == "confirmed"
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
    booking.cancelled_by = user_id
    session.commit()
