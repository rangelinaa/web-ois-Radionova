from datetime import date, datetime, timezone
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import ValidationError

from app import storage
from app.errors import ApiError
from app.schemas import (
    ErrorResponse,
    TrainingCreate,
    TrainingPage,
    TrainingRead,
    TrainingStatus,
    TrainingUpdate,
)

router = APIRouter(prefix="/api/trainings", tags=["Занятия"])

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Занятие не найдено"}}
CONFLICT = {
    409: {
        "model": ErrorResponse,
        "description": "Нарушено бизнес-правило: зал или тренер заняты (BR-6), мест больше, чем в зале, "
        "или меньше, чем занято (BR-7)",
    }
}
WRONG_STATUS = {409: {"model": ErrorResponse, "description": "Действие недоступно в текущем статусе занятия"}}


def to_read(training: dict) -> dict:
    """Добавляет к занятию число свободных мест."""
    return {**training, "free_seats": training["capacity"] - training["booked_count"]}


def get_training_or_404(training_id: int) -> dict:
    training = storage.TRAININGS.get(training_id)
    if training is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "Занятие не найдено", "not_found")
    return training


def check_business_rules(data: dict, training_id: int | None = None, booked_count: int = 0) -> None:
    if data["workout_type_id"] not in storage.WORKOUT_TYPES:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"Вида тренировки {data['workout_type_id']} нет", "unknown_workout_type"
        )
    if data["trainer_id"] not in storage.TRAINERS:
        raise ApiError(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Тренера {data['trainer_id']} нет", "unknown_trainer")
    hall = storage.HALLS.get(data["hall_id"])
    if hall is None:
        raise ApiError(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Зала {data['hall_id']} нет", "unknown_hall")

    # BR-7: мест не больше, чем в зале, и не меньше, чем уже занято
    if data["capacity"] > hall["capacity"]:
        raise ApiError(
            status.HTTP_409_CONFLICT,
            f"Зал «{hall['name']}» вмещает {hall['capacity']} человек, а указано {data['capacity']}",
            "capacity_too_big",
        )
    if data["capacity"] < booked_count:
        raise ApiError(
            status.HTTP_409_CONFLICT,
            f"Занято мест: {booked_count}, вместимость не может быть меньше",
            "capacity_too_low",
        )

    # BR-6: зал и тренер не ведут два занятия одновременно (отменённые не считаются)
    for other in storage.TRAININGS.values():
        if other["id"] == training_id or other["status"] == "cancelled":
            continue
        if not (data["starts_at"] < other["ends_at"] and other["starts_at"] < data["ends_at"]):
            continue
        title = storage.WORKOUT_TYPES[other["workout_type_id"]]["title"]
        period = f"{other['starts_at']:%d.%m %H:%M}–{other['ends_at']:%H:%M}"
        if other["hall_id"] == data["hall_id"]:
            raise ApiError(status.HTTP_409_CONFLICT, f"Зал «{hall['name']}» занят: {title}, {period}", "hall_busy")
        if other["trainer_id"] == data["trainer_id"]:
            trainer = storage.TRAINERS[data["trainer_id"]]
            raise ApiError(
                status.HTTP_409_CONFLICT, f"Тренер {trainer['full_name']} занят: {title}, {period}", "trainer_busy"
            )


@router.get("", response_model=TrainingPage, summary="Расписание занятий")
def list_trainings(
    workout_type_id: Annotated[int | None, Query(description="Только этот вид тренировки", examples=[2])] = None,
    hall_id: Annotated[int | None, Query(description="Только занятия в этом зале", examples=[3])] = None,
    q: Annotated[
        str | None,
        Query(
            min_length=2,
            max_length=50,
            description="Поиск по подстроке в названии вида тренировки, без учёта регистра (от 2 до 50 символов)",
            examples=["йога"],
        ),
    ] = None,
    training_status: Annotated[
        TrainingStatus | None, Query(alias="status", description="Только занятия в этом статусе")
    ] = None,
    date_from: Annotated[date | None, Query(description="Начиная с даты, включительно")] = None,
    date_to: Annotated[date | None, Query(description="По дату, включительно")] = None,
    page: Annotated[int, Query(ge=1, description="Номер страницы")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Занятий на странице")] = 20,
):
    """Занятия по возрастанию времени начала. В ответе число свободных мест.

    Фильтры `workout_type_id`, `hall_id`, `q`, `status`, `date_from`, `date_to` можно сочетать между собой
    и с пагинацией. Поле `total` в ответе — количество занятий после фильтрации.
    """
    trainings = sorted(storage.TRAININGS.values(), key=lambda t: t["starts_at"])
    if workout_type_id is not None:
        trainings = [t for t in trainings if t["workout_type_id"] == workout_type_id]
    if hall_id is not None:
        trainings = [t for t in trainings if t["hall_id"] == hall_id]
    if q is not None:
        needle = q.casefold()
        trainings = [
            t for t in trainings if needle in storage.WORKOUT_TYPES[t["workout_type_id"]]["title"].casefold()
        ]
    if training_status is not None:
        trainings = [t for t in trainings if t["status"] == training_status]
    if date_from is not None:
        trainings = [t for t in trainings if t["starts_at"].date() >= date_from]
    if date_to is not None:
        trainings = [t for t in trainings if t["starts_at"].date() <= date_to]

    start = (page - 1) * size
    items = [to_read(t) for t in trainings[start : start + size]]
    return {"items": items, "total": len(trainings), "page": page, "size": size}


@router.get("/{training_id}", response_model=TrainingRead, responses=NOT_FOUND, summary="Одно занятие")
def get_training(training_id: int):
    return to_read(get_training_or_404(training_id))


@router.post(
    "",
    response_model=TrainingRead,
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT,
    summary="Создать занятие",
)
def create_training(payload: TrainingCreate):
    """Создаёт занятие в статусе «черновик».

    Проверяет, что зал и тренер свободны (BR-6) и что мест не больше, чем вмещает зал (BR-7).
    """
    data = payload.model_dump()
    check_business_rules(data)
    training = {"id": storage.next_training_id(), **data, "booked_count": 0, "status": "draft"}
    storage.TRAININGS[training["id"]] = training
    return to_read(training)


@router.patch(
    "/{training_id}",
    response_model=TrainingRead,
    responses={**NOT_FOUND, **CONFLICT},
    summary="Изменить занятие",
)
def update_training(training_id: int, payload: TrainingUpdate):
    """Меняет только переданные поля. Результат проверяется по тем же правилам, что и при создании.

    Отменённое и проведённое занятие менять нельзя.
    """
    training = get_training_or_404(training_id)
    if training["status"] in ("cancelled", "completed"):
        raise ApiError(status.HTTP_409_CONFLICT, "Отменённое или проведённое занятие менять нельзя", "wrong_status")
    merged = {**training, **payload.model_dump(exclude_unset=True)}
    try:
        checked = TrainingCreate.model_validate(merged).model_dump()
    except ValidationError as exc:
        errors = exc.errors(include_url=False, include_context=False, include_input=False)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, errors) from exc
    check_business_rules(checked, training_id=training_id, booked_count=training["booked_count"])
    training.update(checked)
    return to_read(training)


@router.post(
    "/{training_id}/publish",
    response_model=TrainingRead,
    responses={**NOT_FOUND, **WRONG_STATUS},
    summary="Опубликовать занятие",
)
def publish_training(training_id: int):
    """Переводит черновик в «опубликовано»: на занятие открывается запись. Начало должно быть в будущем."""
    training = get_training_or_404(training_id)
    if training["status"] != "draft":
        raise ApiError(status.HTTP_409_CONFLICT, "Опубликовать можно только черновик", "wrong_status")
    if training["starts_at"] <= datetime.now(timezone.utc):
        raise ApiError(status.HTTP_409_CONFLICT, "Занятие уже началось, опубликовать нельзя", "starts_in_past")
    training["status"] = "published"
    return to_read(training)


@router.post(
    "/{training_id}/cancel",
    response_model=TrainingRead,
    responses={**NOT_FOUND, **WRONG_STATUS},
    summary="Отменить занятие",
)
def cancel_training(training_id: int):
    """Переводит опубликованное занятие в «отменено». Зал и тренер освобождаются (BR-6)."""
    training = get_training_or_404(training_id)
    if training["status"] != "published":
        raise ApiError(status.HTTP_409_CONFLICT, "Отменить можно только опубликованное занятие", "wrong_status")
    training["status"] = "cancelled"
    return to_read(training)


@router.delete(
    "/{training_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**NOT_FOUND, **WRONG_STATUS},
    summary="Удалить черновик занятия",
)
def delete_training(training_id: int):
    """Удаляет только черновик. Опубликованные занятия не удаляются, а отменяются."""
    training = get_training_or_404(training_id)
    if training["status"] != "draft":
        raise ApiError(status.HTTP_409_CONFLICT, "Удалить можно только черновик, остальные занятия отменяют", "wrong_status")
    del storage.TRAININGS[training_id]
