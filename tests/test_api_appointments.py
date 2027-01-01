"""Tests for booking through the API."""

from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from barbershop.booking import BookingService

START = "2030-01-15T10:00:00+00:00"


@pytest.fixture(autouse=True)
def as_owner(client, login_as):
    """These tests check what the endpoints do, so they run as the owner.

    Who may call what is tested in test_api_permissions.py.
    """
    client.headers.update(login_as("owner"))


@pytest.fixture
def ids(client, open_all_week):
    """Create a barber who works every day, a customer and two services."""
    barber_id = client.post("/barbers", json={"name": "Ali", "phone": "073 222 22 22"}).json()["id"]
    open_all_week(barber_id)
    return {
        "barber": barber_id,
        "customer": client.post(
            "/customers",
            json={"name": "Sara", "phone": "073 111 11 11", "email": "sara@example.com"},
        ).json()["id"],
        "haircut": client.post(
            "/services", json={"name": "Haircut", "price": "300", "duration_minutes": 30}
        ).json()["id"],
        "beard": client.post(
            "/services", json={"name": "Beard trim", "price": "150", "duration_minutes": 15}
        ).json()["id"],
    }


def book(client, ids, start=START, services=None, barber=None):
    """Send a booking request with sensible defaults."""
    return client.post(
        "/appointments",
        json={
            "customer_id": ids["customer"],
            "barber_id": barber or ids["barber"],
            "service_ids": services or [ids["haircut"]],
            "start_time": start,
        },
    )


def at(minutes_after_start: int) -> str:
    """A start time a number of minutes after START, as ISO text."""
    return (datetime.fromisoformat(START) + timedelta(minutes=minutes_after_start)).isoformat()


# ---------- Booking ----------

def test_book_appointment(client, ids):
    response = book(client, ids, services=[ids["haircut"], ids["beard"]])

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "scheduled"
    assert Decimal(body["total_price"]) == Decimal("450")
    assert body["total_duration"] == 45
    assert datetime.fromisoformat(body["end_time"]) == datetime.fromisoformat(at(45))


def test_double_booking_is_refused(client, ids):
    book(client, ids)  # 10:00–10:30

    response = book(client, ids, start=at(15))

    assert response.status_code == 422
    assert response.json()["detail"] == "The barber is already booked at that time."


def test_booking_at_the_same_moment_is_409(client, ids, monkeypatch):
    """Two requests at once: the Python check misses the other booking, the database doesn't."""
    book(client, ids)
    monkeypatch.setattr(BookingService, "_is_barber_busy", lambda self, new: False)

    response = book(client, ids)

    assert response.status_code == 409
    assert response.json()["detail"] == "The barber is already booked at that time."


def test_back_to_back_booking_is_allowed(client, ids):
    book(client, ids)  # 10:00–10:30

    assert book(client, ids, start=at(30)).status_code == 201


def test_booking_in_the_past_is_refused(client, ids):
    assert book(client, ids, start="2020-01-15T10:00:00+00:00").status_code == 422


def test_start_time_without_time_zone_is_refused(client, ids):
    assert book(client, ids, start="2030-01-15T10:00:00").status_code == 422


def test_unknown_barber_returns_404(client, ids):
    assert book(client, ids, barber=999).status_code == 404


def test_inactive_service_cannot_be_booked(client, ids):
    client.post(f"/services/{ids['haircut']}/deactivate")

    assert book(client, ids).status_code == 422


# ---------- Status changes ----------

def test_complete_with_tip(client, ids, move_to_past):
    appointment_id = book(client, ids).json()["id"]
    move_to_past(appointment_id)

    response = client.post(f"/appointments/{appointment_id}/complete", json={"tip": "50"})

    assert response.json()["status"] == "completed"
    assert Decimal(response.json()["tip"]) == Decimal("50")


@pytest.mark.parametrize("action", ["complete", "no-show"])
def test_future_appointment_cannot_be_closed(client, ids, action):
    appointment_id = book(client, ids).json()["id"]

    response = client.post(f"/appointments/{appointment_id}/{action}")

    assert response.status_code == 422
    assert response.json()["detail"] == "The appointment hasn't started yet."


def test_started_appointment_can_be_marked_no_show(client, ids, move_to_past):
    appointment_id = book(client, ids).json()["id"]
    move_to_past(appointment_id)

    response = client.post(f"/appointments/{appointment_id}/no-show")

    assert response.json()["status"] == "no_show"


def test_cancelled_appointment_cannot_be_completed(client, ids, move_to_past):
    appointment_id = book(client, ids).json()["id"]
    client.post(f"/appointments/{appointment_id}/cancel")
    move_to_past(appointment_id)  # So it is refused for being cancelled, not for being early

    assert client.post(f"/appointments/{appointment_id}/complete").status_code == 422


def test_cancelled_slot_can_be_booked_again(client, ids):
    appointment_id = book(client, ids).json()["id"]
    client.post(f"/appointments/{appointment_id}/cancel")

    assert book(client, ids).status_code == 201


def test_unknown_appointment_returns_404(client):
    assert client.get("/appointments/999").status_code == 404


# ---------- Listing ----------

def test_list_barber_appointments_by_status(client, ids):
    later_id = book(client, ids, start=at(120)).json()["id"]
    earlier_id = book(client, ids).json()["id"]
    client.post(f"/appointments/{later_id}/cancel")

    url = f"/appointments?barber_id={ids['barber']}"
    everything = client.get(url).json()
    scheduled = client.get(f"{url}&status=scheduled").json()

    assert [a["id"] for a in everything["items"]] == [earlier_id, later_id]  # Earliest first
    assert [a["id"] for a in scheduled["items"]] == [earlier_id]
    assert scheduled["total"] == 1  # The total follows the filter


def test_appointments_come_in_pages(client, ids):
    first_id = book(client, ids).json()["id"]
    second_id = book(client, ids, start=at(60)).json()["id"]
    third_id = book(client, ids, start=at(120)).json()["id"]
    url = f"/appointments?barber_id={ids['barber']}&limit=2"

    first = client.get(url).json()
    second = client.get(f"{url}&offset=2").json()

    assert [a["id"] for a in first["items"]] == [first_id, second_id]
    assert [a["id"] for a in second["items"]] == [third_id]
    assert (first["total"], second["total"]) == (3, 3)


def test_filter_appointments_by_date(client, ids):
    book(client, ids)  # 15 January
    next_day = book(client, ids, start="2030-01-16T10:00:00+00:00").json()["id"]
    book(client, ids, start="2030-01-17T10:00:00+00:00")
    url = f"/appointments?barber_id={ids['barber']}"

    one_day = client.get(f"{url}&from=2030-01-16&to=2030-01-16").json()
    from_only = client.get(f"{url}&from=2030-01-16").json()

    assert [a["id"] for a in one_day["items"]] == [next_day]
    assert (one_day["total"], from_only["total"]) == (1, 2)


@pytest.mark.parametrize("query", ["from=2030-02-01&to=2030-01-01", "to=9999-12-31", "from=soon"])
def test_bad_date_filter_is_422(client, ids, query):
    response = client.get(f"/appointments?barber_id={ids['barber']}&{query}")

    assert response.status_code == 422
