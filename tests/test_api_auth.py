"""Tests for registration, login and /auth/me."""

SARA = {
    "name": "Sara",
    "phone": "073 111 11 11",
    "email": "sara@example.com",
    "password": "long-enough-password",
}


def login(client, email, password):
    return client.post("/auth/login", data={"username": email, "password": password})


def test_register_creates_a_customer_account(client):
    response = client.post("/auth/register", json=SARA)

    assert response.status_code == 201
    assert response.json()["role"] == "customer"
    assert response.json()["customer_id"] is not None
    assert "password" not in response.text  # Neither the password nor its hash is sent


def test_short_password_is_rejected(client):
    assert client.post("/auth/register", json={**SARA, "password": "short"}).status_code == 422


def test_duplicate_email_is_a_conflict(client):
    client.post("/auth/register", json=SARA)

    assert client.post("/auth/register", json=SARA).status_code == 409


def test_login_returns_a_token(client):
    client.post("/auth/register", json=SARA)

    response = login(client, SARA["email"], SARA["password"])

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_wrong_password_and_unknown_email_get_the_same_answer(client):
    client.post("/auth/register", json=SARA)

    wrong_password = login(client, SARA["email"], "wrong-password")
    unknown_email = login(client, "nobody@example.com", "whatever-password")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_me_without_token_is_401(client):
    assert client.get("/auth/me").status_code == 401


def test_me_with_token_shows_the_account(client):
    client.post("/auth/register", json=SARA)
    token = login(client, SARA["email"], SARA["password"]).json()["access_token"]

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["email"] == "sara@example.com"


def test_me_with_garbage_token_is_401(client):
    response = client.get("/auth/me", headers={"Authorization": "Bearer not-a-real-token"})

    assert response.status_code == 401
