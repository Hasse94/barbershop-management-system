"""Tests for the free start time calculation. No database needed."""

from datetime import date, datetime, time, timedelta

from barbershop.availability import free_start_times
from barbershop.schedule import SHOP_TIMEZONE

DAY = date(2030, 1, 14)  # A Monday
LONG_AGO = datetime(2000, 1, 1, tzinfo=SHOP_TIMEZONE)
HALF_HOUR = timedelta(minutes=30)


def at(hour, minute=0):
    """A time on DAY, in shop time."""
    return datetime.combine(DAY, time(hour, minute), SHOP_TIMEZONE)


def test_slots_every_15_minutes_while_the_booking_fits():
    free = free_start_times((at(9), at(10)), HALF_HOUR, busy=[], now=LONG_AGO)

    assert free == [at(9), at(9, 15), at(9, 30)]


def test_booked_time_is_left_out_but_back_to_back_is_fine():
    free = free_start_times((at(9), at(11)), HALF_HOUR, busy=[(at(9, 30), at(10))], now=LONG_AGO)

    assert free == [at(9), at(10), at(10, 15), at(10, 30)]


def test_past_times_are_left_out():
    free = free_start_times((at(9), at(10)), HALF_HOUR, busy=[], now=at(9, 15))

    assert free == [at(9, 30)]


def test_day_off_has_no_slots():
    assert free_start_times(None, HALF_HOUR, busy=[], now=LONG_AGO) == []


def test_booking_longer_than_the_shift_has_no_slots():
    assert free_start_times((at(9), at(10)), timedelta(hours=2), busy=[], now=LONG_AGO) == []
