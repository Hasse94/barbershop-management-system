# Barbershop Management System

A full-stack system for running a barbershop: managing barbers, services and appointments, tracking earnings, and letting customers book online.

I'm building it step by step to strengthen my backend skills, starting with object-oriented Python and working up to a database, a REST API and a frontend.

## Features
- Add and remove barbers (removed barbers keep their history)
- Register customers
- Create appointments with one or more services
- Track appointment status: scheduled, completed, cancelled, no-show
- Earnings reports per barber, with services and tips kept apart
- Manage available services and prices
- User accounts with login and role-based access
- Weekly working hours and days off for each barber
- Search free start times without logging in
- Browse barbers and their weekly hours without logging in
- Paged customer and appointment lists, with appointments filtered by status and date
- No double bookings, even when two customers book at the same moment
- Website in Swedish and English, with light and dark mode

### Roles
- **Owner:** manages barbers, working hours, services, customers and reports
- **Barber:** sees and updates their own appointments
- **Customer:** books and manages their own appointments

## Tech Stack
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic
- **Database:** PostgreSQL
- **Security:** Argon2 password hashing (pwdlib), JWT access tokens (PyJWT)
- **Frontend:** React, TypeScript, Vite
- **Testing:** pytest and ruff for the backend, Vitest and oxlint for the frontend
- **DevOps:** Docker, GitHub Actions, Render, Vercel

## Running it locally

You need Python 3.12+ and PostgreSQL. Create a database user and two databases:

```sql
CREATE USER barbershop_app WITH PASSWORD 'choose-a-password';
CREATE DATABASE barbershop_dev OWNER barbershop_app;
CREATE DATABASE barbershop_test OWNER barbershop_app;
```

Then set up the project:

```bash
git clone https://github.com/Houssam-sabbagh/barbershop-management-system.git
cd barbershop-management-system
python -m venv .venv
.venv\Scripts\Activate.ps1        # Mac/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env              # then fill in .env (see below)
python -m alembic upgrade head    # creates the tables
python -m pytest
```

In `.env`, put your database password in both URLs, and set `JWT_SECRET` to a long random key. This command creates one:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Never commit `.env`: it is ignored by Git on purpose.

## Running the API

```bash
python -m uvicorn barbershop.api.main:app --reload
```

Then open http://127.0.0.1:8000/docs to try every endpoint in the browser.

### Creating the owner account

There is no public way to become owner. Create the account once, from the command line:

```bash
python -m barbershop.create_owner
```

It asks for an email and a password (hidden while typing, at least 8 characters).

### Logging in

1. In `/docs`, click **Authorize**.
2. Enter your email in the **username** field, and your password.
3. Every request you send from `/docs` now carries your token. It is valid for 30 minutes.

Customers create their own account with `POST /auth/register`. The owner creates barber accounts with `POST /auth/barbers`.

### Working hours and free times

A barber can't be booked until the owner sets their working hours with `PUT /barbers/{id}/working-hours`. All hours are Stockholm time. Anyone can then search for free start times:

```
GET /barbers/1/availability?date=2030-01-15&service_ids=1
```

### Double booking

A booking is checked twice. Python checks first and answers 422 if the barber is busy. If two requests arrive at the same moment and both pass that check, a PostgreSQL exclusion constraint lets only one through, and the other gets 409.

### Earnings report

The owner sees every barber's earnings from completed appointments, and a barber sees only their own. Both dates are included, and a period can be at most 366 days:

```
GET /reports/earnings?from=2030-01-01&to=2030-01-31
```

### Long lists

`GET /customers` and `GET /appointments` answer one page at a time. `limit` is 50 by default and at most 100, and `offset` says how many to skip:

```
GET /appointments?barber_id=1&status=scheduled&from=2030-01-01&to=2030-01-31&limit=20&offset=40
```

```json
{"items": [], "total": 312, "limit": 20, "offset": 40}
```

## Running the frontend

You need Node 24.15+. In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173. The site starts in Swedish, and the switches in the corner change the language and the colours.

`npm test` runs the tests, `npm run lint` checks the code style, and `npm run build` builds the finished site.

## Security

- Passwords are stored only as Argon2 hashes, never as plain text.
- A failed login gives the same answer for a wrong email and a wrong password, so the login form can't be used to find out who has an account.
- Every protected endpoint checks who is calling:
  - **401:** no token, or an invalid or expired token
  - **403:** logged in, but the role isn't allowed to do this
  - **404:** the item doesn't exist, or belongs to someone else
- Customers can only see and change their own data, and always book for themselves.
- Barbers can only see and handle their own appointments, and see only their own earnings.
- Services, free times, and barbers' names and weekly hours are public. Only the owner sees barbers' phone numbers, and days off are seen only by the owner and that barber.

The full permission table is in [docs/security-design.md](docs/security-design.md).

## Design documents
- [Domain design](docs/design.md)
- [Database design](docs/database-design.md)
- [Security design](docs/security-design.md)
- [Scheduling and reports design](docs/scheduling-and-reports-design.md)
- [Frontend design](docs/frontend-design.md)

## Roadmap
- [x] Phase 0 – Project setup and Git workflow
- [x] Phase 1 – Domain model in pure Python (OOP)
  - [x] Service
  - [x] Barber and Customer
  - [x] Appointment
  - [x] BarberShop (later replaced by BookingService)

- [x] Phase 2 – Database with PostgreSQL and SQLAlchemy
  - [x] Database connection
  - [x] Schema design
  - [x] Tables and migrations
  - [x] Repositories (save and load)

- [x] Phase 3 – REST API with FastAPI
  - [x] Barbers, customers and services
  - [x] Booking and appointment status changes

- [x] Phase 4 – Authentication and role-based access
  - [x] Security design
  - [x] Accounts, password hashing and login
  - [x] Role and ownership checks on every endpoint

- [x] Phase 5 – Scheduling, availability and earnings reports
  - [x] Scheduling and reports design
  - [x] Working hours and days off
  - [x] Availability search
  - [x] Earnings reports
  - [x] Pagination and filtering
  - [x] Protection against double booking

- [ ] Phase 6 – Frontend
  - [x] Frontend design
  - [x] Project setup, languages and themes
  - [ ] Booking page
  - [ ] Login and confirming a booking
  - [ ] Pages for customers, barbers and the owner

- [ ] Phase 7 – Docker, CI/CD and deployment

## Status
🚧 Phases 0–5 are done. Phase 6 has started: the website has its foundation, with two languages and dark mode. The backend has 255 tests and the frontend 5.

Next: the booking page.
