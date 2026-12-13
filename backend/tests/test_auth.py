"""Tests for registration, login and admin protection."""


def register(client, email="rahim@test.com", password="secret123"):
    return client.post("/api/auth/register", json={"name": "Rahim", "email": email, "password": password})


def login(client, email="rahim@test.com", password="secret123"):
    return client.post("/api/auth/login", data={"username": email, "password": password})


def test_register_and_login(client):
    assert register(client).status_code == 201
    token = login(client).json()["access_token"]
    me = client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["email"] == "rahim@test.com"
    assert me.json()["role"] == "passenger"


def test_duplicate_email_is_409(client):
    register(client)
    assert register(client).status_code == 409


def test_wrong_password_is_401(client):
    register(client)
    assert login(client, password="wrongpass").status_code == 401


def test_me_without_token_is_401(client):
    assert client.get("/api/users/me").status_code == 401


def test_passenger_cannot_use_admin_endpoints(client):
    register(client)
    token = login(client).json()["access_token"]
    stop = {"name_en": "Banani", "latitude": 23.79, "longitude": 90.40}
    response = client.post("/api/stops", json=stop, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403


def test_admin_can_add_a_stop(client, admin_headers):
    stop = {"name_en": "Banani", "latitude": 23.79, "longitude": 90.40}
    assert client.post("/api/stops", json=stop, headers=admin_headers).status_code == 201