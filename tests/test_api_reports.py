"""Tests for the earnings report through the API, including who may see it."""

from decimal import Decimal

import pytest

START = "2030-01-15T10:00:00+00:00"
URL = "/reports/earnings"
JANUARY = {"from": "2020-01-01", "to": "2020-01-31"}  # move_to_past puts visits here


@pytest.fixture
def shop(client, login_as, open_all_week, move_to_past):
    """Two barbers, and one completed visit for Ali: a 300 haircut with a 50 tip."""
    owner = login_as("owner")

    def create(url, data):
        return client.post(url, json=data, headers=owner).json()["id"]

    ali = create("/barbers", {"name": "Ali", "phone": "073 222 22 22"})
    omar = create("/barbers", {"name": "Omar", "phone": "073 333 33 33"})
    open_all_week(ali)
    sara = create(
        "/customers", {"name": "Sara", "phone": "073 111 11 11", "email": "sara@example.com"}
    )
    haircut = create("/services", {"name": "Haircut", "price": "300", "duration_minutes": 30})
    booking = create(
        "/appointments",
        {"customer_id": sara, "barber_id": ali, "service_ids": [haircut], "start_time": START},
    )
    move_to_past(booking)
    client.post(f"/appointments/{booking}/complete", json={"tip": "50"}, headers=owner)

    return {
        "ali": ali,
        "omar": omar,
        "as_owner": owner,
        "as_ali": login_as("barber", barber_id=ali),
        "as_omar": login_as("barber", barber_id=omar),
        "as_sara": login_as("customer", customer_id=sara),
    }


def test_owner_sees_every_barber_and_the_total(client, shop):
    response = client.get(URL, params=JANUARY, headers=shop["as_owner"])

    assert response.status_code == 200
    body = response.json()
    assert (body["from"], body["to"]) == ("2020-01-01", "2020-01-31")
    assert [row["name"] for row in body["barbers"]] == ["Ali", "Omar"]
    assert body["total"]["completed_appointments"] == 1
    assert Decimal(body["total"]["service_revenue"]) == Decimal("300")
    assert Decimal(body["total"]["tips"]) == Decimal("50")
    assert Decimal(body["total"]["total"]) == Decimal("350")


@pytest.mark.parametrize(
    ("person", "barber", "earned"), [("as_ali", "ali", "350"), ("as_omar", "omar", "0")]
)
def test_barber_sees_only_own_row(client, shop, person, barber, earned):
    body = client.get(URL, params=JANUARY, headers=shop[person]).json()

    assert [row["barber_id"] for row in body["barbers"]] == [shop[barber]]
    assert Decimal(body["total"]["total"]) == Decimal(earned)


def test_customer_cannot_see_earnings(client, shop):
    assert client.get(URL, params=JANUARY, headers=shop["as_sara"]).status_code == 403


def test_earnings_need_a_login(client):
    assert client.get(URL, params=JANUARY).status_code == 401


@pytest.mark.parametrize(
    "params",
    [
        {"from": "2020-02-01", "to": "2020-01-01"},  # Ends before it starts
        {"from": "2020-01-01", "to": "2021-01-01"},  # 367 days
        {"from": "2020-01-01"},  # No end date
    ],
)
def test_bad_period_is_422(client, login_as, params):
    assert client.get(URL, params=params, headers=login_as("owner")).status_code == 422
