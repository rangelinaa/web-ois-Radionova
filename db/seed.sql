INSERT INTO users (email, full_name, password_hash, role) VALUES
    ('admin@fitzapis.local', 'Администратор Системы', '-', 'admin'),
    ('irina@fitzapis.local', 'Ирина Котова',          '-', 'trainer'),
    ('gleb@fitzapis.local',  'Глеб Ферзев',           '-', 'trainer'),
    ('anna@fitzapis.local',  'Анна Смирнова',         '-', 'client'),
    ('boris@fitzapis.local', 'Борис Ковалёв',         '-', 'client'),
    ('vera@fitzapis.local',  'Вера Лебедева',         '-', 'client'),
    ('denis@fitzapis.local', 'Денис Орлов',           '-', 'client');

INSERT INTO halls (name, capacity) VALUES
    ('Малый зал',     15),
    ('Большой зал',   30),
    ('Зал для йоги',  12),
    ('Зона растяжки', 10);

INSERT INTO workout_types (title, description, level) VALUES
    ('Здоровая спина', 'Укрепление мышц спины и исправление осанки', 'any'),
    ('Йога',           'Мягкая практика для гибкости и расслабления', 'beginner'),
    ('Пилатес',        'Упражнения для мышц кора и осанки',           'any');

INSERT INTO trainings (workout_type_id, trainer_id, hall_id, starts_at, ends_at, capacity, status)
SELECT wt.id, u.id, h.id, v.starts_at, v.ends_at, v.capacity, v.status
FROM (VALUES
          (1, 'Йога',           'irina@fitzapis.local', 'Зал для йоги',
           timestamptz '2026-12-10 19:00+07', timestamptz '2026-12-10 20:15+07', 12, 'published'),
          (2, 'Здоровая спина', 'gleb@fitzapis.local',  'Малый зал',
           timestamptz '2026-12-11 09:00+07', timestamptz '2026-12-11 10:00+07', 15, 'published'),
          (3, 'Йога',           'irina@fitzapis.local', 'Зал для йоги',
           timestamptz '2026-12-12 19:00+07', timestamptz '2026-12-12 20:00+07', 2,  'published'),
          (4, 'Пилатес',        'irina@fitzapis.local', 'Большой зал',
           timestamptz '2026-12-13 18:00+07', timestamptz '2026-12-13 19:45+07', 30, 'draft'),
          (5, 'Здоровая спина', 'gleb@fitzapis.local',  'Малый зал',
           timestamptz '2026-12-11 09:30+07', timestamptz '2026-12-11 10:30+07', 15, 'cancelled'),
          (6, 'Йога',           'irina@fitzapis.local', 'Зал для йоги',
           timestamptz '2026-12-01 19:00+07', timestamptz '2026-12-01 20:15+07', 12, 'completed')
     ) AS v(n, workout, trainer_email, hall, starts_at, ends_at, capacity, status)
         JOIN workout_types wt ON wt.title = v.workout
         JOIN users u ON u.email = v.trainer_email
         JOIN halls h ON h.name = v.hall
ORDER BY v.n;

INSERT INTO bookings (training_id, user_id, status)
SELECT t.id, u.id, v.status
FROM (VALUES
          (timestamptz '2026-12-10 19:00+07', 'anna@fitzapis.local',  'confirmed'),
          (timestamptz '2026-12-10 19:00+07', 'boris@fitzapis.local', 'confirmed'),
          (timestamptz '2026-12-10 19:00+07', 'denis@fitzapis.local', 'confirmed'),
          (timestamptz '2026-12-11 09:00+07', 'boris@fitzapis.local', 'confirmed'),
          (timestamptz '2026-12-12 19:00+07', 'anna@fitzapis.local',  'confirmed'),
          (timestamptz '2026-12-12 19:00+07', 'vera@fitzapis.local',  'cancelled'),
          (timestamptz '2026-12-01 19:00+07', 'anna@fitzapis.local',  'attended'),
          (timestamptz '2026-12-01 19:00+07', 'boris@fitzapis.local', 'attended')
     ) AS v(starts_at, email, status)
         JOIN trainings t ON t.starts_at = v.starts_at
         JOIN users u ON u.email = v.email
ORDER BY t.id, u.id;

-- Вера отменила запись сама
UPDATE bookings
SET cancelled_at = now(), cancelled_by = user_id
WHERE status = 'cancelled';

-- Число занятых мест = записи, которые не отменены
UPDATE trainings t
SET booked_count = (SELECT count(*) FROM bookings b
                    WHERE b.training_id = t.id AND b.status <> 'cancelled');

INSERT INTO tags (name) VALUES ('для начинающих'), ('утро'), ('вечер'), ('спина');

INSERT INTO training_tags (training_id, tag_id)
SELECT t.id, g.id
FROM (VALUES
          (timestamptz '2026-12-10 19:00+07', 'для начинающих'),
          (timestamptz '2026-12-10 19:00+07', 'вечер'),
          (timestamptz '2026-12-11 09:00+07', 'утро'),
          (timestamptz '2026-12-11 09:00+07', 'спина'),
          (timestamptz '2026-12-12 19:00+07', 'вечер'),
          (timestamptz '2026-12-13 18:00+07', 'для начинающих')
     ) AS v(starts_at, tag)
         JOIN trainings t ON t.starts_at = v.starts_at
         JOIN tags g ON g.name = v.tag
ORDER BY t.id, g.id;

INSERT INTO reviews (training_id, user_id, rating, comment)
SELECT t.id, u.id, v.rating, v.comment
FROM (VALUES
          ('anna@fitzapis.local',  5, 'Отличное занятие, всё понятно объяснили'),
          ('boris@fitzapis.local', 4, 'Хорошая практика, в зале немного тесно')
     ) AS v(email, rating, comment)
         JOIN users u ON u.email = v.email
         JOIN trainings t ON t.starts_at = timestamptz '2026-12-01 19:00+07'
ORDER BY u.id;
