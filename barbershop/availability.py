"""Free start times: when could a booking of a given length begin?

Pure logic with no database and no HTTP, so it is easy to test.
"""

from datetime import datetime, timedelta

SLOT_STEP = timedelta(minutes=15)


def free_start_times(
    shift: tuple[datetime, datetime] | None,
    duration: timedelta,
    busy: list[tuple[datetime, datetime]],
    now: datetime,
) -> list[datetime]:
    """Every start time, 15 minutes apart, where the whole booking is possible.

    Args:
        shift: When the barber starts and stops that day, or None for a day off.
        duration: How long the booking takes (all services together).
        busy: (start, end) of the appointments already booked.
        now: The current time. Times that have passed are left out.
    """
    if shift is None:
        return []
    shift_start, shift_end = shift

    free = []
    start = shift_start
    while start + duration <= shift_end:
        end = start + duration
        # Same rule as AppointmentRepository.has_overlap: back-to-back is allowed.
        overlaps = any(start < busy_end and busy_start < end for busy_start, busy_end in busy)
        if start > now and not overlaps:
            free.append(start)
        start += SLOT_STEP
    return free
