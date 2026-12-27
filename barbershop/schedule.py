"""Working hours and days off: when a barber can take bookings.

All times here are the shop's local time (Europe/Stockholm). A shift like
09:00–18:00 stays 09:00–18:00 when summer time starts or ends; only its
UTC offset changes, and zoneinfo handles that.
"""

from dataclasses import dataclass
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

SHOP_TIMEZONE = ZoneInfo("Europe/Stockholm")


@dataclass(frozen=True)
class WorkingHours:
    """One weekday's shift. weekday: 0 = Monday … 6 = Sunday."""

    weekday: int
    start_time: time
    end_time: time

    def __post_init__(self) -> None:
        """Check the shift right after it is created.

        Raises:
            ValueError: If the weekday is not 0–6, or the shift ends before it starts.
        """
        if not 0 <= self.weekday <= 6:
            raise ValueError("Weekday must be 0 (Monday) to 6 (Sunday).")
        if self.start_time.tzinfo or self.end_time.tzinfo:
            raise ValueError("Working hours are Stockholm time: leave out the time zone.")
        if self.end_time <= self.start_time:
            raise ValueError("A shift must end after it starts.")


class WeeklySchedule:
    """A barber's normal week, plus the dates they have off.

    A weekday without working hours is a day off every week.
    """

    def __init__(self, working_hours: list[WorkingHours], time_off: list[date] | None = None) -> None:
        """Build a schedule.

        Raises:
            ValueError: If two shifts are given for the same weekday.
        """
        self._hours: dict[int, WorkingHours] = {}
        for hours in working_hours:
            if hours.weekday in self._hours:
                raise ValueError("Only one shift per weekday is allowed.")
            self._hours[hours.weekday] = hours
        self._time_off = frozenset(time_off or [])

    @property
    def working_hours(self) -> tuple[WorkingHours, ...]:
        """The shifts, Monday first."""
        return tuple(self._hours[day] for day in sorted(self._hours))

    @property
    def time_off(self) -> tuple[date, ...]:
        """The days off, earliest first."""
        return tuple(sorted(self._time_off))

    def shift_on(self, day: date) -> tuple[datetime, datetime] | None:
        """When the barber starts and stops working on a date, or None for a day off."""
        if day in self._time_off:
            return None
        hours = self._hours.get(day.weekday())
        if hours is None:
            return None
        return (
            datetime.combine(day, hours.start_time, SHOP_TIMEZONE),
            datetime.combine(day, hours.end_time, SHOP_TIMEZONE),
        )

    def covers(self, start: datetime, end: datetime) -> bool:
        """True if the whole period from start to end fits inside one shift."""
        shift = self.shift_on(start.astimezone(SHOP_TIMEZONE).date())
        return shift is not None and shift[0] <= start and end <= shift[1]
