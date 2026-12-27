"""Tests for saving and loading schedules in PostgreSQL."""

from datetime import date, time

import pytest
from sqlalchemy.exc import IntegrityError

from barbershop.barber import Barber
from barbershop.repositories import BarberRepository, ScheduleRepository
from barbershop.schedule import WorkingHours

MONDAY = WorkingHours(0, time(9), time(17))
FRIDAY = WorkingHours(4, time(10), time(14))


@pytest.fixture
def barber_id(session):
    return BarberRepository(session).add(Barber("Ali", "073 222 22 22")).id


def test_barber_without_rows_never_works(session, barber_id):
    schedule = ScheduleRepository(session).get(barber_id)

    assert schedule.working_hours == ()
    assert schedule.time_off == ()


def test_save_and_load_working_hours(session, barber_id):
    repository = ScheduleRepository(session)

    repository.replace_working_hours(barber_id, [FRIDAY, MONDAY])

    assert repository.get(barber_id).working_hours == (MONDAY, FRIDAY)  # Monday first


def test_replace_removes_old_hours(session, barber_id):
    repository = ScheduleRepository(session)
    repository.replace_working_hours(barber_id, [MONDAY, FRIDAY])

    repository.replace_working_hours(barber_id, [FRIDAY])

    assert repository.get(barber_id).working_hours == (FRIDAY,)


def test_add_and_remove_time_off(session, barber_id):
    repository = ScheduleRepository(session)
    repository.add_time_off(barber_id, date(2030, 7, 1))

    assert repository.get(barber_id).time_off == (date(2030, 7, 1),)
    assert repository.remove_time_off(barber_id, date(2030, 7, 1)) is True
    assert repository.get(barber_id).time_off == ()


def test_removing_missing_time_off_returns_false(session, barber_id):
    assert ScheduleRepository(session).remove_time_off(barber_id, date(2030, 7, 1)) is False


def test_same_day_off_twice_is_refused(session, barber_id):
    repository = ScheduleRepository(session)
    repository.add_time_off(barber_id, date(2030, 7, 1))

    with pytest.raises(IntegrityError):
        repository.add_time_off(barber_id, date(2030, 7, 1))
