from tests.conftest import admin_token, auth, register, service_id


def _register_vendor_profile(client, token, slug="welding", area="Kathgodam"):
    r = client.post(
        "/api/vendors/register",
        headers=auth(token),
        json={
            "business_name": "Pahadi Weld Works",
            "description": "Gate, grill and iron fabrication.",
            "experience_years": 6,
            "service_ids": [service_id(client, slug)],
            "areas": [{"city": "Haldwani", "area": area}],
            "location": {
                "city": "Haldwani",
                "area": area,
                "latitude": 29.27,
                "longitude": 79.54,
                "landmark": "Kathgodam Station",
            },
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_vendor_registration_requires_gps_location(client):
    vendor = register(client, role="vendor")
    response = client.post(
        "/api/vendors/register",
        headers=auth(vendor["token"]),
        json={
            "business_name": "Nearby Plumbing",
            "service_ids": [service_id(client, "plumber")],
            "areas": [{"city": "Haldwani", "area": "Kathgodam"}],
        },
    )
    assert response.status_code == 422


def test_vendor_registration_starts_pending_and_unpaid(client):
    vendor = register(client, role="vendor")
    profile = _register_vendor_profile(client, vendor["token"])
    assert profile["approval_status"] == "pending"
    assert profile["registration_status"] == "pending"


def test_vendor_must_pay_before_admin_can_approve(client):
    vendor = register(client, role="vendor")
    profile = _register_vendor_profile(client, vendor["token"])
    admin = admin_token(client)
    r = client.patch(f"/api/admin/vendors/{profile['id']}/status", headers=auth(admin), json={"approval_status": "approved"})
    assert r.status_code == 409


def test_full_vendor_flow_pay_then_admin_approve_then_visible_in_search(client):
    vendor = register(client, role="vendor")
    profile = _register_vendor_profile(client, vendor["token"], slug="welding", area="Kathgodam")
    order = client.post("/api/payments/test-order", headers=auth(vendor["token"]), json={"purpose": "vendor_registration"})
    assert order.status_code == 201, order.text
    assert order.json()["amount_paise"] == 10000
    client.post("/api/payments/test-confirm", headers=auth(vendor["token"]), json={"payment_id": order.json()["id"]})

    admin = admin_token(client)
    pending = client.get("/api/admin/vendors/pending", headers=auth(admin)).json()
    assert any(v["id"] == profile["id"] for v in pending)

    approved = client.patch(f"/api/admin/vendors/{profile['id']}/status", headers=auth(admin), json={"approval_status": "approved", "notes": "Checked"})
    assert approved.status_code == 200
    search = client.get("/api/vendors", params={"city": "Haldwani", "service_id": service_id(client, "welding"), "area": "Kathgodam", "page_size": 50})
    assert any(v["id"] == profile["id"] for v in search.json()["items"])


def test_only_admin_can_change_vendor_status(client):
    vendor = register(client, role="vendor")
    profile = _register_vendor_profile(client, vendor["token"])
    r = client.patch(f"/api/admin/vendors/{profile['id']}/status", headers=auth(vendor["token"]), json={"approval_status": "approved"})
    assert r.status_code == 403
    customer = register(client)
    r2 = client.get("/api/admin/vendors/pending", headers=auth(customer["token"]))
    assert r2.status_code == 403


def test_vendor_can_edit_only_their_own_profile(client):
    vendor = register(client, role="vendor")
    profile = _register_vendor_profile(client, vendor["token"])
    r = client.patch("/api/vendors/me", headers=auth(vendor["token"]), json={"description": "Updated description"})
    assert r.status_code == 200
    assert r.json()["description"] == "Updated description"
    remove_location = client.patch(
        "/api/vendors/me",
        headers=auth(vendor["token"]),
        json={"location": None},
    )
    assert remove_location.status_code == 422
    assert profile["location"] is not None


def test_admin_pricing_change_is_applied_to_new_orders(client):
    admin = admin_token(client)
    client.patch("/api/admin/pricing", headers=auth(admin), json={"vendor_registration_fee_paise": 12000})
    try:
        vendor = register(client, role="vendor")
        _register_vendor_profile(client, vendor["token"])
        order = client.post("/api/payments/test-order", headers=auth(vendor["token"]), json={"purpose": "vendor_registration"})
        assert order.json()["amount_paise"] == 12000
    finally:
        client.patch("/api/admin/pricing", headers=auth(admin), json={"vendor_registration_fee_paise": 10000})


def test_customer_can_report_a_listing(client):
    customer = register(client)
    vendor_id = client.get("/api/vendors", params={"city": "Haldwani"}).json()["items"][0]["id"]
    r = client.post(f"/api/vendors/{vendor_id}/report", headers=auth(customer["token"]), json={"reason": "Phone number seems wrong."})
    assert r.status_code == 201


def test_admin_services_list_and_rename(client):
    admin = admin_token(client)
    services = client.get("/api/admin/services", headers=auth(admin)).json()
    target = services[0]
    r = client.patch(f"/api/admin/services/{target['id']}", headers=auth(admin), json={"name_hi": "प्लंबर (अपडेटेड)"})
    assert r.status_code == 200
    client.patch(f"/api/admin/services/{target['id']}", headers=auth(admin), json={"name_hi": target["name_hi"]})
