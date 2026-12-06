from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator


class WorkoutType(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    level: str


class Hall(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    capacity: int


class TrainingBase(BaseModel):
    workout_type_id: int = Field(examples=[2])
    trainer_id: int = Field(description="Идентификатор тренера", examples=[2])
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
    """Все поля необязательны. Вид тренировки не меняется."""

    trainer_id: int | None = None
    hall_id: int | None = None
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    capacity: int | None = Field(default=None, gt=0, le=200)


class TrainingRead(TrainingBase):
    id: int
    status: str
    free_seats: int = Field(description="Свободно мест")


class TrainingPage(BaseModel):
    items: list[TrainingRead]
    total: int
    page: int
    size: int


class ErrorResponse(BaseModel):
    detail: str = Field(examples=["Занятие не найдено"])
    code: str | None = Field(default=None, examples=["not_found"])
