from datetime import datetime, time, timedelta, timezone

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Booking, Hall, Tag, Training, User, WorkoutType
from app.security import hash_password

TOMSK = timezone(timedelta(hours=7))
DEMO_PASSWORD = "zapis-demo-password"


TODAY = datetime.now(TOMSK).date()


def in_days(days: int, hour: int, minute: int = 0) -> datetime:
    """Дата относительно сегодняшнего дня по Томску: демо-данные не устаревают."""
    return datetime.combine(TODAY + timedelta(days=days), time(hour, minute), TOMSK)


def main() -> None:
    with SessionLocal() as session:
        if session.scalar(select(User.id).limit(1)) is not None:
            print("В базе уже есть данные.")
            return

        def person(email: str, full_name: str, role: str = "client") -> User:
            return User(email=email, full_name=full_name, role=role, password_hash=hash_password(DEMO_PASSWORD))

        admin = person("admin@zapis.local", "Администратор Системы", "admin")
        irina = person("irina@zapis.local", "Ирина Котова", "trainer")
        gleb = person("gleb@zapis.local", "Глеб Ферзев", "trainer")
        maria = person("maria@zapis.local", "Мария Орлова", "trainer")
        anna = person("anna@zapis.local", "Анна Смирнова")
        boris = person("boris@zapis.local", "Борис Ковалёв")
        vera = person("vera@zapis.local", "Вера Лебедева")
        denis = person("denis@zapis.local", "Денис Орлов")
        session.add_all([admin, irina, gleb, maria, anna, boris, vera, denis])

        back = WorkoutType(title="Здоровая спина", slug="back", description="Укрепление мышц спины и исправление осанки", level="any")
        yoga = WorkoutType(title="Йога", slug="yoga", description="Мягкая практика для гибкости и расслабления", level="beginner")
        pilates = WorkoutType(title="Пилатес", slug="pilates", description="Упражнения для мышц кора и осанки", level="any")
        session.add_all([back, yoga, pilates])

        small = Hall(name="Малый зал", capacity=15)
        big = Hall(name="Большой зал", capacity=30)
        yoga_hall = Hall(name="Зал для йоги", capacity=12)
        stretch = Hall(name="Зона растяжки", capacity=10)
        session.add_all([small, big, yoga_hall, stretch])

        yoga_evening = Training(
            workout_type=yoga, trainer=irina, hall=yoga_hall,
            starts_at=in_days(1, 19), ends_at=in_days(1, 20, 15), capacity=12, status="published",
        )
        back_morning = Training(
            workout_type=back, trainer=gleb, hall=small,
            starts_at=in_days(2, 9), ends_at=in_days(2, 10), capacity=15, status="published",
        )
        yoga_small_group = Training(
            workout_type=yoga, trainer=irina, hall=yoga_hall,
            starts_at=in_days(4, 19), ends_at=in_days(4, 20), capacity=2, status="published",
        )
        pilates_basics = Training(
            workout_type=pilates, trainer=irina, hall=big,
            starts_at=in_days(5, 18), ends_at=in_days(5, 19, 45), capacity=30, status="draft",
        )
        back_extra = Training(
            workout_type=back, trainer=gleb, hall=small,
            starts_at=in_days(2, 9, 30), ends_at=in_days(2, 10, 30), capacity=15, status="cancelled",
        )
        yoga_past = Training(
            workout_type=yoga, trainer=irina, hall=yoga_hall,
            starts_at=in_days(-9, 19), ends_at=in_days(-9, 20, 15), capacity=12, status="completed",
        )
        session.add_all([yoga_evening, back_morning, yoga_small_group, pilates_basics, back_extra, yoga_past])
        session.flush()

        # занятия дальше чем через неделю: фильтр «Ближайшие 7 дней» должен их отсекать
        session.add_all([
            Training(workout_type=back, trainer=gleb, hall=small, starts_at=in_days(9, 18), ends_at=in_days(9, 19),
                     capacity=15, status="published"),
            Training(workout_type=pilates, trainer=irina, hall=big, starts_at=in_days(10, 18), ends_at=in_days(10, 19),
                     capacity=30, status="published"),
            Training(workout_type=yoga, trainer=irina, hall=yoga_hall, starts_at=in_days(12, 19),
                     ends_at=in_days(12, 20), capacity=12, status="published"),
            Training(workout_type=back, trainer=gleb, hall=small, starts_at=in_days(16, 9), ends_at=in_days(16, 10),
                     capacity=15, status="published"),
            Training(workout_type=pilates, trainer=maria, hall=stretch, starts_at=in_days(20, 11),
                     ends_at=in_days(20, 12), capacity=10, status="published"),
        ])

        session.add_all([
            Booking(training=yoga_evening, user=anna),
            Booking(training=yoga_evening, user=boris),
            Booking(training=yoga_evening, user=denis),
            Booking(training=back_morning, user=boris),
            Booking(training=yoga_small_group, user=anna),
            Booking(training=yoga_small_group, user=vera, status="cancelled"),
            Booking(training=yoga_past, user=anna, status="attended"),
            Booking(training=yoga_past, user=boris),
        ])

        tags = {name: Tag(name=name) for name in ("для начинающих", "утро", "вечер", "спина")}
        session.add_all(tags.values())
        yoga_evening.tags = [tags["для начинающих"], tags["вечер"]]
        back_morning.tags = [tags["утро"], tags["спина"]]
        yoga_small_group.tags = [tags["вечер"]]
        pilates_basics.tags = [tags["для начинающих"]]

        session.commit()
        print(f"Пароль всех демо-пользователей: {DEMO_PASSWORD}")
        print("Демо-данные загружены: 8 пользователей, 3 вида тренировок, 4 зала, 11 занятий, 8 записей")


if __name__ == "__main__":
    main()
