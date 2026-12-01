from tests.conftest import admin_token, auth, get_session_factory, register, service_id
from app.models.user import User
from app.models.vendor import Vendor


def test_public_search_requires_city(client):
    assert client.get("/api/vendors").status_code == 422


def _register_geolocated_vendor(client, admin, name, area, latitude, longitude, landmark):
    vendor = register(client, role="vendor", name=name)
    profile = client.post(
        "/api/vendors/register",
        headers=auth(vendor["token"]),
        json={
            "business_name": name,
            "service_ids": [service_id(client, "plumber")],
            "areas": [{"city": "Haldwani", "area": area}],
            "location": {
                "city": "Haldwani",
                "area": area,
                "latitude": latitude,
                "longitude": longitude,
                "landmark": landmark,
            },
        },
    )
    assert profile.status_code == 201, profile.text
    order = client.post(
        "/api/payments/test-order",
        headers=auth(vendor["token"]),
        json={"purpose": "vendor_registration"},
    )
    assert order.status_code == 201, order.text
    confirmed = client.post(
        "/api/payments/test-confirm",
        headers=auth(vendor["token"]),
        json={"payment_id": order.json()["id"]},
    )
    assert confirmed.status_code == 200, confirmed.text
    approved = client.patch(
        f"/api/admin/vendors/{profile.json()['id']}/status",
        headers=auth(admin),
        json={"approval_status": "approved"},
    )
    assert approved.status_code == 200, approved.text
    return profile.json()["id"]


def test_gps_search_uses_nearest_area_and_keeps_exact_coordinates_private(client):
    admin = admin_token(client)
    vendor_ids = []
    try:
        vendor_ids.append(
            _register_geolocated_vendor(
                client, admin, "Nearby Plumbing", "Gaulapar", 29.20, 79.48, "Gaulapar Crossing"
            )
        )
        vendor_ids.append(
            _register_geolocated_vendor(
                client, admin, "Farther Plumbing", "Kathgodam", 29.27, 79.54, "Kathgodam Station"
            )
        )

        response = client.get(
            "/api/vendors",
            params={
                "latitude": 29.2001,
                "longitude": 79.4801,
                "service_id": service_id(client, "plumber"),
                "page_size": 50,
            },
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["matched_city"] == "Haldwani"
        assert body["matched_area"] == "Gaulapar"
        assert body["nearest_landmark"] == "Gaulapar Crossing"
        assert body["items"][0]["id"] == vendor_ids[0]
        assert body["items"][0]["distance_km"] < 0.1
        assert "latitude" not in response.text
        assert "longitude" not in response.text
    finally:
        with get_session_factory()() as db:
            for vendor_id in vendor_ids:
                vendor = db.get(Vendor, vendor_id)
                if vendor is not None:
                    user_id = vendor.user_id
                    db.delete(vendor)
                    db.flush()
                    user = db.get(User, user_id)
                    if user is not None:
                        db.delete(user)
            db.commit()


def test_gps_search_requires_both_coordinates(client):
    response = client.get("/api/vendors", params={"latitude": 29.2})
    assert response.status_code == 422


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
