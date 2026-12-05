from datetime import datetime, timedelta, timezone
from itertools import count

TOMSK = timezone(timedelta(hours=7))

WORKOUT_TYPES = {
    1: {"id": 1, "title": "Здоровая спина", "description": "Укрепление мышц спины и исправление осанки", "level": "any"},
    2: {"id": 2, "title": "Йога", "description": "Мягкая практика для гибкости и расслабления", "level": "beginner"},
    3: {"id": 3, "title": "Пилатес", "description": "Упражнения для мышц кора и осанки", "level": "any"},
}

HALLS = {
    1: {"id": 1, "name": "Малый зал", "capacity": 15},
    2: {"id": 2, "name": "Большой зал", "capacity": 30},
    3: {"id": 3, "name": "Зал для йоги", "capacity": 12},
    4: {"id": 4, "name": "Зона растяжки", "capacity": 10},
}

TRAINERS = {
    2: {"id": 2, "full_name": "Ирина Котова"},
    3: {"id": 3, "full_name": "Глеб Ферзев"},
}

TRAININGS = {
    1: {
        "id": 1, "workout_type_id": 2, "trainer_id": 2, "hall_id": 3,
        "starts_at": datetime(2026, 12, 10, 19, 0, tzinfo=TOMSK),
        "ends_at": datetime(2026, 12, 10, 20, 15, tzinfo=TOMSK),
        "capacity": 12, "booked_count": 3, "status": "published",
    },
    2: {
        "id": 2, "workout_type_id": 1, "trainer_id": 3, "hall_id": 1,
        "starts_at": datetime(2026, 12, 11, 9, 0, tzinfo=TOMSK),
        "ends_at": datetime(2026, 12, 11, 10, 0, tzinfo=TOMSK),
        "capacity": 15, "booked_count": 1, "status": "published",
    },
    3: {
        "id": 3, "workout_type_id": 2, "trainer_id": 2, "hall_id": 3,
        "starts_at": datetime(2026, 12, 12, 19, 0, tzinfo=TOMSK),
        "ends_at": datetime(2026, 12, 12, 20, 0, tzinfo=TOMSK),
        "capacity": 2, "booked_count": 1, "status": "published",
    },
    4: {
        "id": 4, "workout_type_id": 3, "trainer_id": 2, "hall_id": 2,
        "starts_at": datetime(2026, 12, 13, 18, 0, tzinfo=TOMSK),
        "ends_at": datetime(2026, 12, 13, 19, 45, tzinfo=TOMSK),
        "capacity": 30, "booked_count": 0, "status": "draft",
    },
    5: {
        "id": 5, "workout_type_id": 1, "trainer_id": 3, "hall_id": 1,
        "starts_at": datetime(2026, 12, 11, 9, 30, tzinfo=TOMSK),
        "ends_at": datetime(2026, 12, 11, 10, 30, tzinfo=TOMSK),
        "capacity": 15, "booked_count": 0, "status": "cancelled",
    },
    6: {
        "id": 6, "workout_type_id": 2, "trainer_id": 2, "hall_id": 3,
        "starts_at": datetime(2026, 12, 1, 19, 0, tzinfo=TOMSK),
        "ends_at": datetime(2026, 12, 1, 20, 15, tzinfo=TOMSK),
        "capacity": 12, "booked_count": 2, "status": "completed",
    },
}

_workout_type_ids = count(start=len(WORKOUT_TYPES) + 1)
_training_ids = count(start=len(TRAININGS) + 1)


def next_workout_type_id() -> int:
    return next(_workout_type_ids)


def next_training_id() -> int:
    return next(_training_ids)
