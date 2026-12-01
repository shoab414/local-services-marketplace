from tests.conftest import auth, register, service_id


def test_public_search_requires_city(client):
    assert client.get("/api/vendors").status_code == 422


def test_public_search_returns_only_approved_vendors_for_category_and_area(client):
    r = client.get("/api/vendors", params={"city": "Haldwani", "service_id": service_id(client, "plumber"), "area": "Gaulapar", "page_size": 50})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 3
    for item in body["items"]:
        assert any(s["slug"] == "plumber" for s in item["services"])
        assert any(a["area"] == "Gaulapar" for a in item["areas"])


def test_public_listing_never_contains_phone_or_email(client):
    r = client.get("/api/vendors", params={"city": "Haldwani", "page_size": 50})
    text = r.text
    assert "+91" not in text
    assert "phone" not in text
    assert "email" not in text
    detail = client.get(f"/api/vendors/{r.json()['items'][0]['id']}")
    assert detail.status_code == 200
    assert "phone" not in detail.text


def test_contact_endpoint_is_forbidden_before_unlock(client):
    customer = register(client)
    vendor_id = client.get("/api/vendors", params={"city": "Haldwani"}).json()["items"][0]["id"]
    r = client.get(f"/api/vendors/{vendor_id}/contact", headers=auth(customer["token"]))
    assert r.status_code == 403
    assert "+91" not in r.text


def test_contact_endpoint_requires_login(client):
    vendor_id = client.get("/api/vendors", params={"city": "Haldwani"}).json()["items"][0]["id"]
    assert client.get(f"/api/vendors/{vendor_id}/contact").status_code == 401


def test_unapproved_vendor_is_hidden_from_search(client):
    vendor = register(client, role="vendor", name="New Plumber")
    client.post(
        "/api/vendors/register",
        headers=auth(vendor["token"]),
        json={"business_name": "Brand New Plumbing", "service_ids": [service_id(client, "plumber")], "areas": [{"city": "Haldwani", "area": "Kathgodam"}]},
    )
    r = client.get("/api/vendors", params={"city": "Haldwani", "page_size": 50, "service_id": service_id(client, "plumber")})
    assert "Brand New Plumbing" not in r.text
