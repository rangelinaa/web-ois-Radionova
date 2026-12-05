from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

Level = Literal["beginner", "any", "advanced"]
TrainingStatus = Literal["draft", "published", "cancelled", "completed"]


class WorkoutType(BaseModel):
    id: int
    title: str
    description: str
    level: Level


class WorkoutTypeCreate(BaseModel):
    """Данные для создания вида тренировки"""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=2, max_length=100, examples=["Стретчинг"])
    description: str = Field(default="", max_length=500, examples=["Растяжка всех групп мышц"])
    level: Level = Field(default="any", examples=["beginner"])


class WorkoutTypeUpdate(BaseModel):
    """Все поля необязательны: меняется только то, что прислали."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=2, max_length=100, examples=["Растяжка"])
    description: str | None = Field(default=None, max_length=500)
    level: Level | None = None


class Hall(BaseModel):
    id: int
    name: str
    capacity: int


class TrainingBase(BaseModel):
    workout_type_id: int = Field(examples=[2])
    trainer_id: int = Field(description="Идентификатор тренера (пользователя с ролью «тренер»)", examples=[2])
    hall_id: int = Field(examples=[3])
    starts_at: AwareDatetime = Field(examples=["2026-12-14T19:00:00+07:00"])
    ends_at: AwareDatetime = Field(examples=["2026-12-14T20:00:00+07:00"])
    capacity: int = Field(gt=0, le=200, description="Число мест в группе", examples=[10])


class TrainingCreate(TrainingBase):
    @model_validator(mode="after")
    def check_time_order(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("Время окончания должно быть позже времени начала")
        return self


class TrainingUpdate(BaseModel):
    """Все поля необязательны: меняется только то, что прислали. Вид тренировки не меняется."""

    trainer_id: int | None = None
    hall_id: int | None = None
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    capacity: int | None = Field(default=None, gt=0, le=200)


class TrainingRead(TrainingBase):
    id: int
    booked_count: int = Field(description="Занято мест")
    free_seats: int = Field(description="Свободно мест: вместимость минус занятые")
    status: TrainingStatus


class TrainingPage(BaseModel):
    items: list[TrainingRead]
    total: int
    page: int
    size: int


class ErrorResponse(BaseModel):
    detail: str = Field(examples=["Занятие не найдено"])
    code: str | None = Field(default=None, examples=["not_found"])
