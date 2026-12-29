"""Tests for working hours, days off, and booking only inside them."""

import pytest

WEEKDAYS_9_TO_18 = [{"weekday": day, "start_time": "09:00", "end_time": "18:00"} for day in range(5)]


@pytest.fixture
def setup(client, login_as):
    """A barber, a customer and a service, created by the owner. Returns ids and headers."""
    owner = login_as("owner")
    client.headers.update(owner)
    barber = client.post("/barbers", json={"name": "Ali", "phone": "073 222 22 22"}).json()["id"]
    customer = client.post(
        "/customers", json={"name": "Sara", "phone": "073 111 11 11", "email": "sara@example.com"}
    ).json()["id"]
    haircut = client.post(
        "/services", json={"name": "Haircut", "price": "300", "duration_minutes": 30}
    ).json()["id"]
    return {"barber": barber, "customer": customer, "haircut": haircut,
            "as_customer": login_as("customer", customer_id=customer)}


def book(client, setup, start):
    return client.post(
        "/appointments",
        json={"customer_id": setup["customer"], "barber_id": setup["barber"],
              "service_ids": [setup["haircut"]], "start_time": start},
    )


# ---------- Working hours ----------

def test_owner_sets_working_hours(client, setup):
    response = client.put(f"/barbers/{setup['barber']}/working-hours", json=WEEKDAYS_9_TO_18)

    assert response.status_code == 200
    assert [h["weekday"] for h in response.json()["working_hours"]] == [0, 1, 2, 3, 4]


def test_new_week_replaces_the_old_one(client, setup):
    url = f"/barbers/{setup['barber']}/working-hours"
    client.put(url, json=WEEKDAYS_9_TO_18)

    response = client.put(url, json=[WEEKDAYS_9_TO_18[0]])  # Only Mondays now

    assert [h["weekday"] for h in response.json()["working_hours"]] == [0]


@pytest.mark.parametrize(
    "shift",
    [
        {"weekday": 7, "start_time": "09:00", "end_time": "18:00"},  # No 8th weekday
        {"weekday": 0, "start_time": "18:00", "end_time": "09:00"},  # Ends before it starts
    ],
)
def test_invalid_shift_is_refused(client, setup, shift):
    response = client.put(f"/barbers/{setup['barber']}/working-hours", json=[shift])

    assert response.status_code == 422


def test_two_shifts_on_one_day_are_refused(client, setup):
    shifts = [WEEKDAYS_9_TO_18[0], {"weekday": 0, "start_time": "19:00", "end_time": "20:00"}]

    assert client.put(f"/barbers/{setup['barber']}/working-hours", json=shifts).status_code == 422


def test_customer_cannot_change_working_hours(client, setup):
    response = client.put(
        f"/barbers/{setup['barber']}/working-hours",
        json=WEEKDAYS_9_TO_18,
        headers=setup["as_customer"],
    )

    assert response.status_code == 403


def test_customer_cannot_see_the_schedule(client, setup):
    response = client.get(f"/barbers/{setup['barber']}/schedule", headers=setup["as_customer"])

    assert response.status_code == 403


def test_barber_sees_only_their_own_schedule(client, setup, login_as):
    omar = client.post("/barbers", json={"name": "Omar", "phone": "073 333 33 33"}).json()["id"]
    as_ali = login_as("barber", barber_id=setup["barber"])

    own = client.get(f"/barbers/{setup['barber']}/schedule", headers=as_ali)
    other = client.get(f"/barbers/{omar}/schedule", headers=as_ali)

    assert own.status_code == 200
    assert other.status_code == 404


def test_schedule_of_unknown_barber_is_404(client, setup):
    assert client.get("/barbers/999/schedule").status_code == 404


# ---------- Days off ----------

def test_add_and_remove_time_off(client, setup):
    url = f"/barbers/{setup['barber']}/time-off"

    added = client.post(url, json={"day": "2030-07-01"})
    removed = client.delete(f"{url}/2030-07-01")

    assert added.status_code == 201
    assert added.json()["time_off"] == ["2030-07-01"]
    assert removed.status_code == 204
    assert client.get(f"/barbers/{setup['barber']}/schedule").json()["time_off"] == []


def test_same_day_off_twice_is_a_conflict(client, setup):
    url = f"/barbers/{setup['barber']}/time-off"
    client.post(url, json={"day": "2030-07-01"})

    assert client.post(url, json={"day": "2030-07-01"}).status_code == 409


def test_removing_a_missing_day_off_is_404(client, setup):
    assert client.delete(f"/barbers/{setup['barber']}/time-off/2030-07-01").status_code == 404


# ---------- Booking only inside working hours ----------
# 2030-01-15 is a Tuesday. In January, Stockholm is UTC+01:00.

def test_booking_inside_working_hours(client, setup):
    client.put(f"/barbers/{setup['barber']}/working-hours", json=WEEKDAYS_9_TO_18)

    assert book(client, setup, "2030-01-15T09:00:00+01:00").status_code == 201


@pytest.mark.parametrize(
    "start",
    [
        "2030-01-15T08:45:00+01:00",  # Starts before the shift
        "2030-01-15T17:45:00+01:00",  # Ends after the shift (30-minute haircut)
        "2030-01-19T10:00:00+01:00",  # Saturday: no working hours
    ],
)
def test_booking_outside_working_hours_is_refused(client, setup, start):
    client.put(f"/barbers/{setup['barber']}/working-hours", json=WEEKDAYS_9_TO_18)

    response = book(client, setup, start)

    assert response.status_code == 422
    assert response.json()["detail"] == "The barber isn't working at that time."


def test_booking_on_a_day_off_is_refused(client, setup):
    client.put(f"/barbers/{setup['barber']}/working-hours", json=WEEKDAYS_9_TO_18)
    client.post(f"/barbers/{setup['barber']}/time-off", json={"day": "2030-01-15"})

    assert book(client, setup, "2030-01-15T10:00:00+01:00").status_code == 422


def test_barber_without_working_hours_cannot_be_booked(client, setup):
    assert book(client, setup, "2030-01-15T10:00:00+01:00").status_code == 422
