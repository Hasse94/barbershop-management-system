"""Who may do what: one test per rule in docs/security-design.md.

401: no token.  403: the role isn't allowed.  404: someone else's data.
"""

import pytest

START = "2030-01-15T10:00:00+00:00"


@pytest.fixture
def shop(client, login_as, open_all_week):
    """A small shop: two barbers, two customers, one service and one booking.

    Returns the ids, and a login header for every person.
    """
    owner = login_as("owner")

    def create(url, data):
        return client.post(url, json=data, headers=owner).json()["id"]

    ali = create("/barbers", {"name": "Ali", "phone": "073 222 22 22"})
    omar = create("/barbers", {"name": "Omar", "phone": "073 333 33 33"})
    open_all_week(ali)
    open_all_week(omar)
    sara = create(
        "/customers", {"name": "Sara", "phone": "073 111 11 11", "email": "sara@example.com"}
    )
    lina = create(
        "/customers", {"name": "Lina", "phone": "073 111 11 11", "email": "lina@example.com"}
    )
    haircut = create("/services", {"name": "Haircut", "price": "300", "duration_minutes": 30})
    booking = create(
        "/appointments",
        {"customer_id": sara, "barber_id": ali, "service_ids": [haircut], "start_time": START},
    )
    return {
        "ali": ali, "omar": omar, "sara": sara, "lina": lina,
        "haircut": haircut, "booking": booking,
        "as_owner": owner,
        "as_ali": login_as("barber", barber_id=ali),
        "as_omar": login_as("barber", barber_id=omar),
        "as_sara": login_as("customer", customer_id=sara),
        "as_lina": login_as("customer", customer_id=lina),
    }


# ---------- 401: not logged in ----------

def test_no_token_is_401(client):
    assert client.get("/barbers/manage").status_code == 401


def test_services_are_public(client):
    assert client.get("/services").status_code == 200


# ---------- 403: wrong role ----------

@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("post", "/barbers"),
        ("get", "/barbers/manage"),
        ("post", "/services"),
        ("patch", "/services/1"),
        ("get", "/customers"),
        ("post", "/auth/barbers"),
    ],
)
def test_customer_cannot_do_owner_actions(client, shop, method, url):
    response = client.request(method, url, json={}, headers=shop["as_sara"])

    assert response.status_code == 403


def test_barber_cannot_see_customers(client, shop):
    response = client.get(f"/customers/{shop['sara']}", headers=shop["as_ali"])

    assert response.status_code == 403


def test_barber_cannot_book(client, shop):
    response = client.post("/appointments", json={}, headers=shop["as_ali"])

    assert response.status_code == 403


def test_customer_cannot_complete(client, shop):
    url = f"/appointments/{shop['booking']}/complete"

    assert client.post(url, headers=shop["as_sara"]).status_code == 403


# ---------- Customers: own data only ----------

def test_customer_sees_own_profile_but_not_others(client, shop):
    own = client.get(f"/customers/{shop['sara']}", headers=shop["as_sara"])
    other = client.get(f"/customers/{shop['lina']}", headers=shop["as_sara"])

    assert own.status_code == 200
    assert other.status_code == 404


def test_customer_cannot_update_someone_else(client, shop):
    response = client.patch(
        f"/customers/{shop['lina']}", json={"phone": "073 222 22 22"}, headers=shop["as_sara"]
    )

    assert response.status_code == 404


def test_customer_always_books_for_themselves(client, shop):
    response = client.post(
        "/appointments",
        json={
            "customer_id": shop["lina"],  # Tries to book in Lina's name
            "barber_id": shop["omar"],
            "service_ids": [shop["haircut"]],
            "start_time": START,
        },
        headers=shop["as_sara"],
    )

    assert response.status_code == 201
    assert response.json()["customer_id"] == shop["sara"]  # Booked for Sara anyway


def test_owner_must_say_which_customer(client, shop):
    response = client.post(
        "/appointments",
        json={"barber_id": shop["omar"], "service_ids": [shop["haircut"]], "start_time": START},
        headers=shop["as_owner"],
    )

    assert response.status_code == 422


# ---------- Appointments: own only, 404 for others ----------

@pytest.mark.parametrize(
    ("person", "expected"),
    [("as_owner", 200), ("as_sara", 200), ("as_ali", 200), ("as_lina", 404), ("as_omar", 404)],
)
def test_who_can_see_an_appointment(client, shop, person, expected):
    response = client.get(f"/appointments/{shop['booking']}", headers=shop[person])

    assert response.status_code == expected


def test_only_own_barber_can_complete(client, shop, move_to_past):
    move_to_past(shop["booking"])
    url = f"/appointments/{shop['booking']}/complete"

    assert client.post(url, headers=shop["as_omar"]).status_code == 404
    assert client.post(url, headers=shop["as_ali"]).status_code == 200


def test_other_customer_cannot_cancel(client, shop):
    url = f"/appointments/{shop['booking']}/cancel"

    assert client.post(url, headers=shop["as_lina"]).status_code == 404
    assert client.post(url, headers=shop["as_sara"]).status_code == 200


def test_barber_lists_only_own_appointments(client, shop):
    own = client.get("/appointments", headers=shop["as_ali"])
    other = client.get(f"/appointments?barber_id={shop['ali']}", headers=shop["as_omar"])

    assert [a["id"] for a in own.json()["items"]] == [shop["booking"]]
    assert other.status_code == 404


# ---------- Barber accounts ----------

def test_owner_creates_a_barber_account_that_can_log_in(client, shop):
    karim = client.post(
        "/barbers", json={"name": "Karim", "phone": "073 333 33 33"}, headers=shop["as_owner"]
    ).json()["id"]
    account = {"barber_id": karim, "email": "karim@example.com", "password": "long-enough-pw"}

    created = client.post("/auth/barbers", json=account, headers=shop["as_owner"])
    login = client.post(
        "/auth/login", data={"username": "karim@example.com", "password": "long-enough-pw"}
    )

    assert created.status_code == 201
    assert created.json()["role"] == "barber"
    assert login.status_code == 200


def test_a_barber_can_only_have_one_account(client, shop):
    """Omar already has an account (from the shop fixture)."""
    account = {"barber_id": shop["omar"], "email": "omar2@example.com", "password": "long-enough-pw"}

    assert client.post("/auth/barbers", json=account, headers=shop["as_owner"]).status_code == 409


def test_barber_account_for_unknown_barber_is_404(client, shop):
    account = {"barber_id": 999, "email": "x@example.com", "password": "long-enough-pw"}

    assert client.post("/auth/barbers", json=account, headers=shop["as_owner"]).status_code == 404
