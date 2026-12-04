from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="WEB-ОИС API",
    description="API записи на тренировки в спортзал с ограничением мест в группе",
    version="0.1.0"
)

EVENTS = [
    {"id": 1, "title": "Открытое занятие по йоге", "club": "Йога", "room": "Зал для йоги"},
    {"id": 2, "title": "Комплекс упражнений для начинающих на здоровую осанку", "club": "Здоровая спина", "room": "Малый зал"}
]

CLUBS = [
    {"id": 1, "name": "Здоровая спина"},
    {"id": 2, "name": "Йога"},
    {"id": 3, "name": "Пилатес"}
]

ROOMS = [
    {"id": 1, "name": "Малый зал", "building": "Корпус А", "capacity": 15},
    {"id": 2, "name": "Большой зал", "building": "Корпус А", "capacity": 30},
    {"id": 3, "name": "Зал для йоги", "building": "Корпус Б", "capacity": 12}
]

@app.get("/api/health")
def health():
    return { "status": "ok" }

@app.get("/api/events")
def list_events():
    return EVENTS

@app.get("/api/events/{event_id}")
def get_event(event_id: int):
    for event in EVENTS:
        if event["id"] == event_id:
            return event
    raise HTTPException(status_code=404, detail="Мероприятие не найдено")

@app.get("/api/clubs")
def list_clubs():
    return CLUBS

@app.get("/api/clubs/{club_id}")
def get_club(club_id: int):
    for club in CLUBS:
        if club["id"] == club_id:
            return club
    raise HTTPException(status_code=404, detail="Клуб не найден")

@app.get("/api/rooms")
def list_rooms():
    return ROOMS
