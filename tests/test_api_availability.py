"""Tests for the public availability endpoint."""

import pytest

MONDAY = "2030-01-14"
MONDAY_9_TO_11 = [{"weekday": 0, "start_time": "09:00", "end_time": "11:00"}]


@pytest.fixture
def setup(client, login_as):
    """A barber who works Mondays 09:00–11:00, a customer and a 30-minute haircut."""
    client.headers.update(login_as("owner"))
    barber = client.post("/barbers", json={"name": "Ali", "phone": "073 222 22 22"}).json()["id"]
    customer = client.post(
        "/customers", json={"name": "Sara", "phone": "073 111 11 11", "email": "sara@example.com"}
    ).json()["id"]
    haircut = client.post(
        "/services", json={"name": "Haircut", "price": "300", "duration_minutes": 30}
    ).json()["id"]
    client.put(f"/barbers/{barber}/working-hours", json=MONDAY_9_TO_11)
    return {"barber": barber, "customer": customer, "haircut": haircut}


def search(client, setup, day=MONDAY):
    return client.get(
        f"/barbers/{setup['barber']}/availability",
        params={"date": day, "service_ids": [setup["haircut"]]},
    )


def free_times(client, setup, day=MONDAY):
    """The free start times as "HH:MM" text."""
    return [start[11:16] for start in search(client, setup, day).json()["free_start_times"]]


def book(client, setup, start):
    """Book the haircut on Monday and return the appointment id."""
    response = client.post(
        "/appointments",
        json={"customer_id": setup["customer"], "barber_id": setup["barber"],
              "service_ids": [setup["haircut"]], "start_time": f"{MONDAY}T{start}:00+01:00"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_anyone_can_search_without_logging_in(client, setup):
    client.headers.clear()

    response = search(client, setup)

    assert response.status_code == 200
    assert response.json()["date"] == MONDAY
    assert response.json()["duration_minutes"] == 30
    assert response.json()["free_start_times"][0] == "2030-01-14T09:00:00+01:00"


def test_booked_time_is_not_offered(client, setup):
    book(client, setup, "09:30")

    assert free_times(client, setup) == ["09:00", "10:00", "10:15", "10:30"]


def test_cancelled_booking_frees_the_time(client, setup):
    appointment = book(client, setup, "09:30")

    client.post(f"/appointments/{appointment}/cancel")

    assert "09:30" in free_times(client, setup)


def test_day_off_has_no_free_times(client, setup):
    client.post(f"/barbers/{setup['barber']}/time-off", json={"day": MONDAY})

    assert free_times(client, setup) == []


def test_weekday_without_working_hours_has_no_free_times(client, setup):
    assert free_times(client, setup, day="2030-01-15") == []  # A Tuesday


def test_inactive_barber_has_no_free_times(client, setup):
    client.post(f"/barbers/{setup['barber']}/deactivate")

    assert free_times(client, setup) == []


def test_summer_time_uses_the_summer_offset(client, setup):
    response = search(client, setup, day="2030-07-15")  # A Monday in July

    assert response.json()["free_start_times"][0] == "2030-07-15T09:00:00+02:00"


def test_inactive_service_is_refused(client, setup):
    client.post(f"/services/{setup['haircut']}/deactivate")

    assert search(client, setup).status_code == 422


@pytest.mark.parametrize(
    "url, expected",
    [
        ("/barbers/{barber}/availability?date=2030-01-14", 422),  # No service chosen
        ("/barbers/{barber}/availability?date=2030-01-14&service_ids=999999", 404),
        ("/barbers/999999/availability?date=2030-01-14&service_ids={haircut}", 404),
    ],
)
def test_bad_searches_are_refused(client, setup, url, expected):
    assert client.get(url.format(**setup)).status_code == expected
