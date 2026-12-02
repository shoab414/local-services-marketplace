from tests.conftest import admin_token, auth, get_session_factory, register, service_id
from app.models.user import User
from app.models.vendor import Vendor


def test_public_search_requires_city(client):
    assert client.get("/api/vendors").status_code == 422


def _register_geolocated_vendor(
    client, admin, name, area, latitude, longitude, landmark, service_slug="plumber", city="Haldwani"
):
    vendor = register(client, role="vendor", name=name)
    profile = client.post(
        "/api/vendors/register",
        headers=auth(vendor["token"]),
        json={
            "business_name": name,
            "service_ids": [service_id(client, service_slug)],
            "areas": [{"city": city, "area": area}],
            "location": {
                "city": city,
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


def test_area_search_falls_back_to_nearest_area_for_selected_service(client):
    admin = admin_token(client)
    vendor_ids = []
    try:
        vendor_ids.append(
            _register_geolocated_vendor(
                client,
                admin,
                "Central Area Electrician",
                "Central",
                29.20,
                79.48,
                "Central Market",
                service_slug="electrician",
                city="Testville",
            )
        )
        vendor_ids.append(
            _register_geolocated_vendor(
                client,
                admin,
                "Riverside Plumber",
                "Riverside",
                29.21,
                79.49,
                "Riverside Bridge",
                city="Testville",
            )
        )

        response = client.get(
            "/api/vendors",
            params={
                "city": "Testville",
                "area": "Central",
                "service_id": service_id(client, "plumber"),
                "page_size": 50,
            },
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["fallback"] is True
        assert body["matched_city"] == "Testville"
        assert body["matched_area"] == "Riverside"
        assert body["nearest_landmark"] == "Riverside Bridge"
        assert body["total"] == 1
        assert body["items"][0]["id"] == vendor_ids[1]
        assert body["items"][0]["distance_km"] > 0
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


def test_area_and_gps_fallback_only_return_selected_service_within_10_km(client):
    admin = admin_token(client)
    vendor_ids = []
    try:
        vendor_ids.append(
            _register_geolocated_vendor(
                client,
                admin,
                "Fallback Area Electrician",
                "Origin",
                0,
                0,
                "Origin Market",
                service_slug="electrician",
                city="Radiusville",
            )
        )
        vendor_ids.append(
            _register_geolocated_vendor(
                client,
                admin,
                "Nearby Radius Plumber",
                "Nearby",
                0.05,
                0,
                "Nearby Bridge",
                city="Radiusville",
            )
        )
        vendor_ids.append(
            _register_geolocated_vendor(
                client,
                admin,
                "Out of Range Plumber",
                "Far",
                0.1,
                0,
                "Far Station",
                city="Radiusville",
            )
        )
        plumber_id = service_id(client, "plumber")

        area_response = client.get(
            "/api/vendors",
            params={"city": "Radiusville", "area": "Origin", "service_id": plumber_id, "page_size": 50},
        )
        gps_response = client.get(
            "/api/vendors",
            params={"latitude": 0, "longitude": 0, "service_id": plumber_id, "page_size": 50},
        )

        for response in (area_response, gps_response):
            assert response.status_code == 200, response.text
            body = response.json()
            assert body["fallback"] is True
            assert body["matched_area"] == "Nearby"
            assert body["total"] == 1
            assert body["items"][0]["id"] == vendor_ids[1]
            assert body["items"][0]["distance_km"] < 10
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


def test_gps_search_enforces_10_km_when_nearest_area_has_service_vendor(client):
    admin = admin_token(client)
    vendor_ids = []
    try:
        vendor_ids.append(
            _register_geolocated_vendor(
                client,
                admin,
                "Origin Electrician",
                "Origin",
                0,
                0,
                "Origin Market",
                service_slug="electrician",
                city="Radiusville",
            )
        )
        vendor_ids.append(
            _register_geolocated_vendor(
                client,
                admin,
                "Out of Range Origin Plumber",
                "Origin",
                0.12,
                0,
                "Origin Market",
                city="Radiusville",
            )
        )
        vendor_ids.append(
            _register_geolocated_vendor(
                client,
                admin,
                "Nearby Plumber",
                "Nearby",
                0.05,
                0,
                "Nearby Bridge",
                city="Radiusville",
            )
        )
        vendor_ids.append(
            _register_geolocated_vendor(
                client,
                admin,
                "Out of Range Plumber",
                "Far",
                0.11,
                0,
                "Far Station",
                city="Radiusville",
            )
        )

        response = client.get(
            "/api/vendors",
            params={
                "latitude": 0,
                "longitude": 0,
                "service_id": service_id(client, "plumber"),
                "page_size": 50,
            },
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["fallback"] is True
        assert body["total"] == 1
        assert [item["id"] for item in body["items"]] == [vendor_ids[2]]
        assert body["items"][0]["distance_km"] < 10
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
        json={
            "business_name": "Brand New Plumbing",
            "service_ids": [service_id(client, "plumber")],
            "areas": [{"city": "Haldwani", "area": "Kathgodam"}],
            "location": {
                "city": "Haldwani",
                "area": "Kathgodam",
                "latitude": 29.27,
                "longitude": 79.54,
                "landmark": "Kathgodam Station",
            },
        },
    )
    r = client.get("/api/vendors", params={"city": "Haldwani", "page_size": 50, "service_id": service_id(client, "plumber")})
    assert "Brand New Plumbing" not in r.text
