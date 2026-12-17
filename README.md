# Barbershop Management System

A full-stack system for running a barbershop: managing barbers, services and appointments, tracking earnings, and letting customers book online.

I'm building it step by step to strengthen my backend skills, starting with object-oriented Python and working up to a database, a REST API and a frontend.

## Features
- Add and remove barbers (removed barbers keep their history)
- Register customers
- Create appointments with one or more services
- Track appointment status: scheduled, completed, cancelled, no-show
- Calculate each barber's earnings, including tips
- Manage available services and prices

### Roles
- **Owner:** manages barbers, services and reports
- **Barber:** sees and updates their own appointments
- **Customer:** books and manages their own appointments

## Tech Stack
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic
- **Database:** PostgreSQL
- **Frontend:** React, TypeScript, Vite
- **Testing:** pytest, ruff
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
git clone https://github.com/Hasse94/barbershop-management-system.git
cd barbershop-management-system
python -m venv .venv
.venv\Scripts\Activate.ps1        # Mac/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env              # then put your password in .env
python -m alembic upgrade head    # creates the tables
python -m pytest
```

## Running the API

```bash
python -m uvicorn barbershop.api.main:app --reload
```

Then open http://127.0.0.1:8000/docs to try every endpoint in the browser.

## Roadmap
- [x] Phase 0 – Project setup and Git workflow
- [x] Phase 1 – Domain model in pure Python (OOP)
  - [x] Service
  - [x] Barber and Customer
  - [x] Appointment
  - [x] BarberShop

- [x] Phase 2 – Database with PostgreSQL and SQLAlchemy
  - [x] Database connection
  - [x] Schema design
  - [x] Tables and migrations
  - [x] Repositories (save and load)

- [x] Phase 3 – REST API with FastAPI
  - [x] Barbers, customers and services
  - [x] Booking and appointment status changes

- [ ] Phase 4 – Authentication and role-based access

- [ ] Phase 5 – Earnings reports and availability search

- [ ] Phase 6 – Frontend

- [ ] Phase 7 – Docker, CI/CD and deployment

## Status
✅ Phase 3 is done: the full API works, with 138 tests.

🚧 Working on Phase 4: login and role-based access.
