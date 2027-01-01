# Database Design

The domain classes in `barbershop/` stay pure Python. A separate database layer
saves and loads them (Option B: repository pattern).

## Diagram

```mermaid
erDiagram
    BARBERS ||--o{ APPOINTMENTS : "has"
    CUSTOMERS ||--o{ APPOINTMENTS : "books"
    APPOINTMENTS ||--|{ APPOINTMENT_ITEMS : "contains"
    SERVICES ||--o{ APPOINTMENT_ITEMS : "used in"
```

## Tables

### barbers
| Column | Type | Rules |
|---|---|---|
| id | integer | Primary key, assigned by the database |
| name | text | Not null |
| phone | text | Not null |
| is_active | boolean | Not null, default true |

### customers
| Column | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| name | text | Not null |
| phone | text | Not null |
| email | text | Not null, unique |

### services
| Column | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| name | text | Not null, unique |
| price | numeric(10, 2) | Not null, check price >= 0 |
| duration_minutes | integer | Not null, check duration_minutes > 0 |
| is_active | boolean | Not null, default true |

### appointments
| Column | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| customer_id | integer | Not null, foreign key → customers.id |
| barber_id | integer | Not null, foreign key → barbers.id |
| start_time | timestamp with time zone | Not null |
| end_time | timestamp with time zone | Not null, start time + the length of its services |
| status | text | Not null, one of: scheduled, completed, cancelled, no_show |
| tip | numeric(10, 2) | Not null, default 0, check tip >= 0 |

Index on (barber_id, start_time): makes "this barber's appointments" fast.

Exclusion constraint `ex_appointments_no_overlap`: two scheduled appointments for the same barber can't overlap.

### appointment_items
| Column | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| appointment_id | integer | Not null, foreign key → appointments.id, deleted with its appointment |
| service_id | integer | Not null, foreign key → services.id |
| price | numeric(10, 2) | Not null, snapshot of the price at booking time |
| duration_minutes | integer | Not null, snapshot of the duration at booking time |

## Decisions
- **Money:** `numeric(10, 2)`, an exact decimal, never a floating-point number. Matches `Decimal` in Python.
- **Time:** `timestamp with time zone`, stored in UTC.
- **Soft delete:** barbers and services are deactivated, never deleted, so old appointments keep their links.
- **Calculated values are not stored:** total price and total duration are computed from `appointment_items`. The end time is the exception: the database needs it to compare appointments.
- **Double booking:** checked in Python (`BookingService`) for a clear message, and guaranteed by a PostgreSQL exclusion constraint.
- **Personal data (GDPR):** only name, phone and email are stored for customers.
