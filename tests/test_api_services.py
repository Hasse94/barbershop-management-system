"""Tests for the /services endpoints."""

from decimal import Decimal

import pytest

HAIRCUT = {"name": "Haircut", "price": "300", "duration_minutes": 30}


@pytest.fixture(autouse=True)
def as_owner(client, login_as):
    """These tests check what the endpoints do, so they run as the owner.

    Who may call what is tested in test_api_permissions.py.
    """
    client.headers.update(login_as("owner"))

def test_add_service(client):
    response = client.post("/services", json=HAIRCUT)

    assert response.status_code == 201
    assert Decimal(response.json()["price"]) == Decimal("300")


def test_negative_price_is_rejected(client):
    response = client.post("/services", json={**HAIRCUT, "price": "-1"})

    assert response.status_code == 422


def test_duplicate_service_name_is_a_conflict(client):
    client.post("/services", json=HAIRCUT)

    assert client.post("/services", json=HAIRCUT).status_code == 409


def test_update_price(client):
    service_id = client.post("/services", json=HAIRCUT).json()["id"]

    response = client.patch(f"/services/{service_id}", json={"price": "350"})

    assert Decimal(response.json()["price"]) == Decimal("350")


def test_deactivate_service(client):
    service_id = client.post("/services", json=HAIRCUT).json()["id"]

    response = client.post(f"/services/{service_id}/deactivate")

    assert response.json()["is_active"] is False


def test_list_only_active_services(client):
    client.post("/services", json=HAIRCUT)
    old_id = client.post(
        "/services", json={"name": "Old style", "price": "200", "duration_minutes": 20}
    ).json()["id"]
    client.post(f"/services/{old_id}/deactivate")

    names = [s["name"] for s in client.get("/services?active_only=true").json()]

    assert names == ["Haircut"]
