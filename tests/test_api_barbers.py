"""Tests for the /barbers endpoints, through real HTTP requests."""

import pytest


@pytest.fixture(autouse=True)
def as_owner(client, login_as):
    """These tests check what the endpoints do, so they run as the owner.

    Who may call what is tested in test_api_permissions.py.
    """
    client.headers.update(login_as("owner"))


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_barber(client):
    response = client.post("/barbers", json={"name": "Ali", "phone": "073 222 22 22"})

    assert response.status_code == 201
    body = response.json()
    assert body["id"] is not None
    assert body["phone"] == "0732222222"  # Cleaned by the domain validator
    assert body["is_active"] is True


def test_invalid_phone_is_rejected_with_reason(client):
    response = client.post("/barbers", json={"name": "Ali", "phone": "abc"})

    assert response.status_code == 422
    assert response.json()["detail"] == "Phone number is not valid."


def test_missing_field_is_rejected(client):
    response = client.post("/barbers", json={"name": "Ali"})

    assert response.status_code == 422


def test_list_barbers(client):
    client.post("/barbers", json={"name": "Ali", "phone": "073 222 22 22"})
    client.post("/barbers", json={"name": "Omar", "phone": "073 333 33 33"})

    names = [barber["name"] for barber in client.get("/barbers").json()]

    assert names == ["Ali", "Omar"]


def test_unknown_barber_returns_404(client):
    assert client.get("/barbers/999").status_code == 404


def test_deactivate_barber(client):
    barber_id = client.post("/barbers", json={"name": "Ali", "phone": "073 222 22 22"}).json()["id"]

    response = client.post(f"/barbers/{barber_id}/deactivate")

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_public_list_hides_phone_and_inactive_barbers(client):
    ali = client.post("/barbers", json={"name": "Ali", "phone": "073 222 22 22"}).json()["id"]
    omar = client.post("/barbers", json={"name": "Omar", "phone": "073 333 33 33"}).json()["id"]
    monday = {"weekday": 0, "start_time": "09:00", "end_time": "18:00"}
    client.put(f"/barbers/{ali}/working-hours", json=[monday])
    client.post(f"/barbers/{omar}/deactivate")
    client.headers.clear()  # A visitor who is not logged in

    barbers = client.get("/barbers").json()

    assert barbers == [
        {
            "id": ali,
            "name": "Ali",
            "working_hours": [{"weekday": 0, "start_time": "09:00:00", "end_time": "18:00:00"}],
        }
    ]
    assert client.get(f"/barbers/{ali}").json() == barbers[0]
    assert client.get(f"/barbers/{omar}").status_code == 404


def test_owner_list_has_phones_and_inactive_barbers(client):
    ali = client.post("/barbers", json={"name": "Ali", "phone": "073 222 22 22"}).json()["id"]
    client.post(f"/barbers/{ali}/deactivate")

    barbers = client.get("/barbers/manage").json()

    assert barbers == [{"id": ali, "name": "Ali", "phone": "0732222222", "is_active": False}]
