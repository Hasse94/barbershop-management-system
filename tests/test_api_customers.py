"""Tests for the /customers endpoints."""

import pytest

SARA = {"name": "Sara", "phone": "073 111 11 11", "email": "Sara@Example.com"}


@pytest.fixture(autouse=True)
def as_owner(client, login_as):
    """These tests check what the endpoints do, so they run as the owner.

    Who may call what is tested in test_api_permissions.py.
    """
    client.headers.update(login_as("owner"))


def test_register_customer(client):
    response = client.post("/customers", json=SARA)

    assert response.status_code == 201
    assert response.json()["email"] == "sara@example.com"  # Cleaned by the domain


def test_invalid_email_is_rejected(client):
    response = client.post("/customers", json={**SARA, "email": "not-an-email"})

    assert response.status_code == 422


def test_duplicate_email_is_a_conflict(client):
    client.post("/customers", json=SARA)

    response = client.post("/customers", json={**SARA, "name": "Other Sara"})

    assert response.status_code == 409
    assert response.json()["detail"] == "This conflicts with existing data."


def test_update_only_the_phone(client):
    customer_id = client.post("/customers", json=SARA).json()["id"]

    response = client.patch(f"/customers/{customer_id}", json={"phone": "073 222 22 22"})

    assert response.json()["phone"] == "0732222222"
    assert response.json()["email"] == "sara@example.com"  # Unchanged


def test_invalid_update_changes_nothing(client):
    customer_id = client.post("/customers", json=SARA).json()["id"]

    response = client.patch(
        f"/customers/{customer_id}", json={"phone": "073 222 22 22", "email": "bad"}
    )

    assert response.status_code == 422
    assert client.get(f"/customers/{customer_id}").json()["phone"] == "0731111111"
