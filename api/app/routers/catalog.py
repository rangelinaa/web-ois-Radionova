from fastapi import APIRouter, status
from sqlalchemy import select

from app.auth import CurrentUser, ensure_admin
from app.db import SessionDep
from app.errors import ApiError
from app.models import Hall as HallModel
from app.models import User as UserModel
from app.models import WorkoutType as WorkoutTypeModel
from app.schemas import ErrorResponse, Hall, Trainer, WorkoutType

router = APIRouter(prefix="/api", tags=["Справочники"])


@router.get("/workout-types", response_model=list[WorkoutType], summary="Виды тренировок")
def list_workout_types(session: SessionDep):
    return session.scalars(select(WorkoutTypeModel).order_by(WorkoutTypeModel.title)).all()


@router.get(
    "/workout-types/{workout_type_id}",
    response_model=WorkoutType,
    responses={404: {"model": ErrorResponse, "description": "Вид тренировки не найден"}},
    summary="Один вид тренировки",
)
def get_workout_type(workout_type_id: int, session: SessionDep):
    workout_type = session.get(WorkoutTypeModel, workout_type_id)
    if workout_type is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "Вид тренировки не найден", "not_found")
    return workout_type


@router.get(
    "/workout-types/slug/{slug}",
    response_model=WorkoutType,
    responses={404: {"model": ErrorResponse, "description": "Вид тренировки не найден"}},
    summary="Вид тренировки по slug",
)
def get_workout_type_by_slug(slug: str, session: SessionDep):
    workout_type = session.scalars(select(WorkoutTypeModel).where(WorkoutTypeModel.slug == slug)).first()
    if workout_type is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "Вид тренировки не найден", "not_found")
    return workout_type


@router.get("/halls", response_model=list[Hall], summary="Залы")
def list_halls(session: SessionDep):
    return session.scalars(select(HallModel).order_by(HallModel.name)).all()


@router.get(
    "/trainers",
    response_model=list[Trainer],
    responses={
        401: {"model": ErrorResponse, "description": "Не выполнен вход"},
        403: {"model": ErrorResponse, "description": "Только администратор"},
    },
    summary="Тренеры (для формы занятия)",
)
def list_trainers(user: CurrentUser, session: SessionDep):
    ensure_admin(user)
    return session.scalars(
        select(UserModel).where(UserModel.role == "trainer", UserModel.is_active).order_by(UserModel.full_name)
    ).all()
