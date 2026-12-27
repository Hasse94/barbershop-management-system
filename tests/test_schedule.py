"""Tests for working hours and the weekly schedule (no database needed)."""

from datetime import date, datetime, time, timedelta, timezone

import pytest

from barbershop.schedule import SHOP_TIMEZONE, WeeklySchedule, WorkingHours

TUESDAY = date(2030, 1, 15)
NINE_TO_SIX = WorkingHours(1, time(9), time(18))  # Tuesdays 09:00–18:00


def local(day: date, hour: int, minute: int = 0) -> datetime:
    """A Stockholm time on a given day."""
    return datetime.combine(day, time(hour, minute), SHOP_TIMEZONE)


# ---------- WorkingHours rules ----------

@pytest.mark.parametrize("weekday", [-1, 7])
def test_weekday_must_be_0_to_6(weekday):
    with pytest.raises(ValueError):
        WorkingHours(weekday, time(9), time(18))


def test_shift_must_end_after_it_starts():
    with pytest.raises(ValueError):
        WorkingHours(1, time(18), time(9))


def test_times_with_a_time_zone_are_refused():
    with pytest.raises(ValueError):
        WorkingHours(1, time(9, tzinfo=timezone.utc), time(18))


def test_only_one_shift_per_weekday():
    with pytest.raises(ValueError):
        WeeklySchedule([NINE_TO_SIX, WorkingHours(1, time(10), time(12))])


# ---------- Shifts ----------

def test_shift_on_a_working_day():
    assert WeeklySchedule([NINE_TO_SIX]).shift_on(TUESDAY) == (local(TUESDAY, 9), local(TUESDAY, 18))


def test_weekday_without_hours_is_a_day_off():
    wednesday = date(2030, 1, 16)

    assert WeeklySchedule([NINE_TO_SIX]).shift_on(wednesday) is None


def test_time_off_wins_over_working_hours():
    assert WeeklySchedule([NINE_TO_SIX], time_off=[TUESDAY]).shift_on(TUESDAY) is None


def test_summer_time_keeps_local_hours():
    """09:00 stays 09:00 in summer; only the UTC offset changes (+02:00 instead of +01:00)."""
    summer_tuesday = date(2030, 7, 16)

    start, _ = WeeklySchedule([NINE_TO_SIX]).shift_on(summer_tuesday)

    assert start.hour == 9
    assert start.utcoffset().total_seconds() == 2 * 3600


# ---------- covers() ----------

@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        ((9, 0), (9, 30), True),     # Starts exactly when the shift starts
        ((17, 30), (18, 0), True),   # Ends exactly when the shift ends
        ((8, 45), (9, 15), False),   # Starts too early
        ((17, 45), (18, 15), False),  # Ends too late
    ],
)
def test_covers(start, end, expected):
    schedule = WeeklySchedule([NINE_TO_SIX])

    assert schedule.covers(local(TUESDAY, *start), local(TUESDAY, *end)) is expected


def test_covers_works_with_utc_times():
    """10:00 UTC in January is 11:00 in Stockholm: inside the shift."""
    start = datetime(2030, 1, 15, 10, 0, tzinfo=timezone.utc)

    assert WeeklySchedule([NINE_TO_SIX]).covers(start, start + timedelta(minutes=30))
