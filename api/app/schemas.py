from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field, model_validator


class WorkoutType(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    slug: str
    description: str
    level: str


class Hall(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    capacity: int


class Trainer(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str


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
    """Все поля необязательны."""

    trainer_id: int | None = None
    hall_id: int | None = None
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    capacity: int | None = Field(default=None, gt=0, le=200)


class TrainingRead(TrainingBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workout_type: WorkoutType
    hall: Hall
    status: str
    free_seats: int = Field(description="Свободно мест: вместимость минус действующие записи")


class TrainingPage(BaseModel):
    items: list[TrainingRead]
    total: int
    page: int
    size: int


class ErrorResponse(BaseModel):
    detail: str = Field(examples=["Занятие не найдено"])
    code: str | None = Field(default=None, examples=["not_found"])


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str


class RegisterRequest(BaseModel):
    email: EmailStr = Field(examples=["new.client@example.com"])
    full_name: str = Field(min_length=2, max_length=200, examples=["Иванова Мария"])
    password: str = Field(min_length=15, max_length=128, examples=["correct horse battery"])


class LoginRequest(BaseModel):
    email: str = Field(examples=["anna@zapis.local"])
    password: str = Field(examples=["zapis-demo-password"])


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(examples=["zapis-demo-password"])
    new_password: str = Field(min_length=15, max_length=128, examples=["new correct horse battery"])


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    training_id: int
    user_id: int
    status: str
    created_at: AwareDatetime


class Participant(BaseModel):
    user_id: int
    full_name: str
    email: str
    status: str
    created_at: AwareDatetime


class MyBooking(BaseModel):
    booking_id: int
    training_id: int
    workout_type: str
    starts_at: AwareDatetime
    hall: str
