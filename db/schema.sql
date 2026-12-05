CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE users (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email           text NOT NULL,
    full_name       text NOT NULL,
    password_hash   text NOT NULL,
    role            text NOT NULL DEFAULT 'client'
        CHECK (role IN ('client', 'trainer', 'admin')),
    is_active       boolean NOT NULL DEFAULT true,
    created_at      timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX users_email_key ON users (lower(email));

CREATE TABLE halls (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name            text NOT NULL UNIQUE,
    capacity        integer NOT NULL CHECK (capacity > 0)
);

CREATE TABLE workout_types (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title           text NOT NULL UNIQUE,
    description     text NOT NULL DEFAULT '',
    level           text NOT NULL DEFAULT 'any'
        CHECK (level IN ('beginner', 'any', 'advanced'))
);

-- Занятие. booked_count — число занятых мест (записи, которые не отменены).
CREATE TABLE trainings (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    workout_type_id bigint NOT NULL REFERENCES workout_types (id),
    trainer_id      bigint NOT NULL REFERENCES users (id),
    hall_id         bigint NOT NULL REFERENCES halls (id),
    starts_at       timestamptz NOT NULL,
    ends_at         timestamptz NOT NULL,
    capacity        integer NOT NULL CHECK (capacity > 0),
    booked_count    integer NOT NULL DEFAULT 0,
    status          text NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'published', 'cancelled', 'completed')),
    created_at      timestamptz NOT NULL DEFAULT now(),

    CONSTRAINT trainings_time_order CHECK (ends_at > starts_at),
    CONSTRAINT trainings_booked_range CHECK (booked_count BETWEEN 0 AND capacity),
    -- BR-6: зал и тренер не ведут два пересекающихся занятия (отменённые не считаются)
    CONSTRAINT trainings_hall_no_overlap EXCLUDE USING gist (
        hall_id WITH =, tstzrange(starts_at, ends_at) WITH &&
    ) WHERE (status <> 'cancelled'),
    CONSTRAINT trainings_trainer_no_overlap EXCLUDE USING gist (
        trainer_id WITH =, tstzrange(starts_at, ends_at) WITH &&
    ) WHERE (status <> 'cancelled')
);

CREATE INDEX trainings_starts_at_idx ON trainings (starts_at);

CREATE TABLE bookings (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    training_id     bigint NOT NULL REFERENCES trainings (id) ON DELETE CASCADE,
    user_id         bigint NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    status          text NOT NULL DEFAULT 'confirmed'
        CHECK (status IN ('confirmed', 'cancelled', 'attended', 'missed')),
    created_at      timestamptz NOT NULL DEFAULT now(),
    cancelled_at    timestamptz,
    cancelled_by    bigint REFERENCES users (id)
);

-- BR-2: у клиента не больше одной действующей записи на занятие
CREATE UNIQUE INDEX bookings_one_active ON bookings (training_id, user_id)
    WHERE status IN ('confirmed', 'attended', 'missed');

-- Теги занятий

CREATE TABLE tags (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name            text NOT NULL UNIQUE
);

CREATE TABLE training_tags (
    training_id     bigint NOT NULL REFERENCES trainings (id) ON DELETE CASCADE,
    tag_id          bigint NOT NULL REFERENCES tags (id),
    PRIMARY KEY (training_id, tag_id)
);

CREATE INDEX training_tags_tag_id_idx ON training_tags (tag_id);

-- Отзывы о занятиях

CREATE TABLE reviews (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    training_id     bigint NOT NULL,
    user_id         bigint NOT NULL,
    rating          integer NOT NULL,
    comment         text,
    created_at      timestamptz NOT NULL DEFAULT now(),

    CONSTRAINT reviews_training_fk FOREIGN KEY (training_id) REFERENCES trainings (id) ON DELETE CASCADE,
    CONSTRAINT reviews_user_fk FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT reviews_rating_range CHECK (rating BETWEEN 1 AND 5),
    CONSTRAINT reviews_one_per_user_training UNIQUE (training_id, user_id)
);
