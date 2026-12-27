# Scheduling and Reports Design

## Goals
- Customers can only book when the barber is actually working.
- Anyone can see which times are free, without seeing who booked the rest.
- The owner sees how much each barber earned, with tips kept apart.
- Long lists stay fast as the shop grows.
- Two bookings for the same time can never both succeed, even at the same moment.

## Time zones
- The shop works in **Europe/Stockholm** time. Working hours like "09:00–18:00"
  are local times, and stay correct when summer time starts or ends.
- The database stores every timestamp with a time zone (as before).
- The API accepts and returns times with a time zone. Dates without a time,
  like `2030-01-15`, mean that day in Stockholm.

## Working hours

New table `working_hours`: a barber's normal week.

| Column | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| barber_id | integer | Foreign key → barbers.id, not null |
| weekday | integer | 0 = Monday … 6 = Sunday |
| start_time | time | Not null, local time |
| end_time | time | Not null, after start_time |

Rules:
- One row per barber and weekday (unique barber_id + weekday).
- A weekday with no row is a day off.
- One shift per day. Lunch breaks are not supported in this phase.

New table `time_off`: dates when a barber doesn't work (vacation, sick day).

| Column | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| barber_id | integer | Foreign key → barbers.id, not null |
| date | date | Not null, unique per barber |

## Booking rules (added)
A booking is refused (422) if:
- the barber doesn't work that weekday, or has time off that date, or
- the appointment starts before the shift starts, or ends after it ends.

The appointment must fit completely inside the shift.

## Availability search

`GET /barbers/{id}/availability?date=2030-01-15&service_ids=1&service_ids=2`

Returns the start times when all the chosen services fit, in **15-minute steps**:

```json
{"barber_id": 1, "date": "2030-01-15", "duration_minutes": 45,
 "free_start_times": ["2030-01-15T09:00:00+01:00", "2030-01-15T09:15:00+01:00"]}
```

How it works:
1. Take the barber's shift for that day. No shift, or time off → empty list.
2. Try every start time from the shift start, 15 minutes apart.
3. Keep a time if the whole appointment fits inside the shift, doesn't overlap
   a scheduled appointment, and isn't in the past.

It is **public**, like the service list: it shows only free times, never who
booked the others. Inactive barbers have no free times.

## Earnings reports

`GET /reports/earnings?from=2030-01-01&to=2030-01-31`

- Counts **completed** appointments that start within the period.
- `from` and `to` are dates in Stockholm time, both days included.
- Service revenue and tips are reported separately, plus the total.
- Calculated in the database (`SUM` and `GROUP BY`), not by loading every
  appointment into Python, so it stays fast with years of data.

```json
{"from": "2030-01-01", "to": "2030-01-31",
 "barbers": [{"barber_id": 1, "name": "Ali", "completed_appointments": 42,
              "service_revenue": "12600.00", "tips": "850.00", "total": "13450.00"}],
 "total": {"completed_appointments": 42, "service_revenue": "12600.00",
           "tips": "850.00", "total": "13450.00"}}
```

| Who | Sees |
|---|---|
| Owner | Every barber |
| Barber | Only their own row |
| Customer | 403 |

The period may be at most 366 days, so one request can't scan the whole history.

## Pagination and filtering

Lists that grow forever get pages: `GET /customers` and `GET /appointments`.

- `?limit=50&offset=0`. Default limit 50, maximum 100.
- The answer includes the total count, so a frontend can show "page 2 of 7":

```json
{"items": [...], "total": 312, "limit": 50, "offset": 0}
```

- `GET /appointments` also gets `from` and `to` dates, next to the existing
  `status` filter.
- Barbers and services stay plain lists: a shop has a handful of them.

## Double booking at the same moment

Today the "is the barber busy?" check runs in Python. If two customers book
the same slot at the same moment, both checks can pass before either booking
is saved.

Fix: a PostgreSQL **exclusion constraint** on `appointments`. The database
refuses two scheduled appointments for the same barber whose times overlap.
The losing request gets 409. The Python check stays, because it gives a
clearer message in the normal case.

This needs an `end_time` column on `appointments` (today it is calculated),
because the database can only compare columns it stores.

## Not in this phase
- Lunch breaks or several shifts per day
- Different opening hours per date (holidays for the whole shop)
- Earnings per service, or charts (the frontend can add these later)
