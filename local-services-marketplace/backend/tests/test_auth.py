from tests.conftest import auth, register


def test_register_and_login(client):
    user = register(client, name="Asha Devi")
    r = client.post("/api/auth/login", json={"phone": user["phone"], "password": "Secret@123"})
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "customer"


def test_wrong_password_gives_generic_error(client):
    user = register(client)
    r = client.post("/api/auth/login", json={"phone": user["phone"], "password": "wrong-pass"})
    assert r.status_code == 401
    assert "incorrect" in r.json()["detail"]


def test_unknown_phone_gives_same_generic_error(client):
    r = client.post("/api/auth/login", json={"phone": "+919111111111", "password": "whatever1"})
    assert r.status_code == 401


def test_duplicate_phone_rejected(client):
    user = register(client)
    r = client.post("/api/auth/register", json={"full_name": "Other", "phone": user["phone"], "password": "Secret@123"})
    assert r.status_code == 409


def test_invalid_phone_rejected_with_422(client):
    r = client.post("/api/auth/register", json={"full_name": "Bad Phone", "phone": "12345", "password": "Secret@123"})
    assert r.status_code == 422


def test_protected_route_without_token_is_401(client):
    assert client.get("/api/auth/me").status_code == 401


def test_bad_token_is_401(client):
    assert client.get("/api/auth/me", headers=auth("not.a.token")).status_code == 401


def test_admin_role_cannot_be_chosen_at_registration(client):
    r = client.post("/api/auth/register", json={"full_name": "Sneaky", "phone": "+919222222222", "password": "Secret@123", "role": "admin"})
    assert r.status_code == 422
