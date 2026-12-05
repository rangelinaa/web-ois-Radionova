from fastapi import FastAPI, HTTPException

app = FastAPI(
        title="Запись на групповые тренировки в спортзале",
    description="API записи на групповые тренировки в спортзале",
    version="0.1.0"
)

TRAININGS = [
    {"id": 1, "workout_type": "Йога", "hall": "Зал для йоги"},
    {"id": 2, "workout_type": "Здоровая спина", "hall": "Малый зал"}
]

WORKOUT_TYPES = [
    {"id": 1, "title": "Здоровая спина"},
    {"id": 2, "title": "Йога"},
    {"id": 3, "title": "Пилатес"}
]

HALLS = [
    {"id": 1, "name": "Малый зал", "capacity": 15},
    {"id": 2, "name": "Большой зал", "capacity": 30},
    {"id": 3, "name": "Зал для йоги", "capacity": 12}
]

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.get("/api/trainings")
def list_trainings():
    return TRAININGS

@app.get("/api/trainings/{training_id}")
def get_training(training_id: int):
    for training in TRAININGS:
        if training["id"] == training_id:
            return training
    raise HTTPException(status_code=404, detail="Занятие не найдено")

@app.get("/api/workout-types")
def list_workout_types():
    return WORKOUT_TYPES

@app.get("/api/workout-types/{workout_type_id}")
def get_workout_type(workout_type_id: int):
    for workout_type in WORKOUT_TYPES:
        if workout_type["id"] == workout_type_id:
            return workout_type
    raise HTTPException(status_code=404, detail="Вид тренировки не найден")

@app.get("/api/halls")
def list_halls():
    return HALLS
