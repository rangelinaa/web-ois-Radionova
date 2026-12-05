from fastapi import APIRouter, HTTPException, status
from pydantic import ValidationError

from app import storage
from app.errors import ApiError
from app.schemas import ErrorResponse, Hall, WorkoutType, WorkoutTypeCreate, WorkoutTypeUpdate

router = APIRouter(prefix="/api", tags=["Справочники"])

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Вид тренировки не найден"}}
TITLE_TAKEN = {409: {"model": ErrorResponse, "description": "Вид тренировки с таким названием уже есть"}}


def trainings_word(count: int) -> str:
    """«1 занятие», «2 занятия», «5 занятий»."""
    if count % 10 == 1 and count % 100 != 11:
        return f"{count} занятие"
    if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
        return f"{count} занятия"
    return f"{count} занятий"


def get_workout_type_or_404(workout_type_id: int) -> dict:
    workout_type = storage.WORKOUT_TYPES.get(workout_type_id)
    if workout_type is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "Вид тренировки не найден", "not_found")
    return workout_type


def check_title_is_free(title: str, workout_type_id: int | None = None) -> None:
    """Название уникально без учёта регистра. При изменении сам вид не считается."""
    for other in storage.WORKOUT_TYPES.values():
        if other["id"] != workout_type_id and other["title"].casefold() == title.casefold():
            raise ApiError(
                status.HTTP_409_CONFLICT,
                f"Вид тренировки «{other['title']}» уже есть",
                "title_taken",
            )


@router.get("/workout-types", response_model=list[WorkoutType], summary="Виды тренировок")
def list_workout_types():
    return list(storage.WORKOUT_TYPES.values())


@router.get(
    "/workout-types/{workout_type_id}",
    response_model=WorkoutType,
    responses=NOT_FOUND,
    summary="Один вид тренировки",
)
def get_workout_type(workout_type_id: int):
    return get_workout_type_or_404(workout_type_id)


@router.post(
    "/workout-types",
    response_model=WorkoutType,
    status_code=status.HTTP_201_CREATED,
    responses=TITLE_TAKEN,
    summary="Создать вид тренировки",
)
def create_workout_type(payload: WorkoutTypeCreate):
    """Создаёт вид тренировки. Название от 2 до 100 символов, уникально без учёта регистра.

    При пустом или слишком длинном названии вернётся 422.
    """
    check_title_is_free(payload.title)
    workout_type = {"id": storage.next_workout_type_id(), **payload.model_dump()}
    storage.WORKOUT_TYPES[workout_type["id"]] = workout_type
    return workout_type


@router.patch(
    "/workout-types/{workout_type_id}",
    response_model=WorkoutType,
    responses={**NOT_FOUND, **TITLE_TAKEN},
    summary="Изменить вид тренировки",
)
def update_workout_type(workout_type_id: int, payload: WorkoutTypeUpdate):
    """Меняет только переданные поля (например, переименовывает). Новое название должно быть свободным."""
    workout_type = get_workout_type_or_404(workout_type_id)
    merged = {**workout_type, **payload.model_dump(exclude_unset=True)}
    try:
        checked = WorkoutTypeCreate.model_validate(merged).model_dump()
    except ValidationError as exc:
        errors = exc.errors(include_url=False, include_context=False, include_input=False)
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, errors) from exc
    check_title_is_free(checked["title"], workout_type_id=workout_type_id)
    workout_type.update(checked)
    return workout_type


@router.delete(
    "/workout-types/{workout_type_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **NOT_FOUND,
        409: {"model": ErrorResponse, "description": "У вида тренировки есть занятия, в ответе указано сколько"},
    },
    summary="Удалить вид тренировки",
)
def delete_workout_type(workout_type_id: int):
    """Удаляет вид тренировки. Если у него есть занятия, удалить нельзя."""
    get_workout_type_or_404(workout_type_id)
    count = sum(1 for t in storage.TRAININGS.values() if t["workout_type_id"] == workout_type_id)
    if count:
        raise ApiError(
            status.HTTP_409_CONFLICT,
            f"Нельзя удалить вид тренировки: у него {trainings_word(count)}",
            "has_trainings",
        )
    del storage.WORKOUT_TYPES[workout_type_id]


@router.get("/halls", response_model=list[Hall], summary="Залы")
def list_halls():
    return list(storage.HALLS.values())
