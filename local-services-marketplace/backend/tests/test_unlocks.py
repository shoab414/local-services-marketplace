from tests.conftest import admin_token, auth, register, service_id


def _order_and_confirm(client, token, purpose="contact_unlock", **scope):
    r = client.post("/api/payments/test-order", headers=auth(token), json={"purpose": purpose, **scope})
    assert r.status_code == 201, r.text
    payment = r.json()
    c = client.post("/api/payments/test-confirm", headers=auth(token), json={"payment_id": payment["id"]})
    assert c.status_code == 200, c.text
    return c.json()


def _plumber_scope(client, area="Gaulapar"):
    return {"service_id": service_id(client, "plumber"), "city": "Haldwani", "area": area}


def test_unlock_package_grants_three_contacts_and_contacts_become_visible(client):
    customer = register(client)
    paid = _order_and_confirm(client, customer["token"], **_plumber_scope(client))
    assert paid["status"] == "succeeded"
    assert paid["amount_paise"] == 10000

    unlock = client.post("/api/unlocks", headers=auth(customer["token"]), json={"payment_id": paid["id"]})
    assert unlock.status_code == 200, unlock.text
    body = unlock.json()
    assert body["granted_profiles"] == 3
    assert body["shortfall"] is False

    vendor_id = body["unlocked_vendors"][0]["id"]
    contact = client.get(f"/api/vendors/{vendor_id}/contact", headers=auth(customer["token"]))
    assert contact.status_code == 200
    assert contact.json()["contact_phone"].startswith("+91")

    mine = client.get("/api/customers/me/unlocked", headers=auth(customer["token"]))
    assert {v["id"] for v in mine.json()} == {v["id"] for v in body["unlocked_vendors"]}


def test_unlock_order_refused_when_no_providers_listed_for_area(client):
    customer = register(client)
    r = client.post(
        "/api/payments/test-order",
        headers=auth(customer["token"]),
        json={"purpose": "contact_unlock", "service_id": service_id(client, "plumber"), "city": "Nainital", "area": None},
    )
    assert r.status_code == 409
    assert "No providers are listed" in r.json()["detail"]


def test_unlock_order_refused_when_fewer_than_three_remain(client):
    """Admin suspends one plumber in Kathgodam, leaving 2: the customer must not be charged for 3."""
    admin = admin_token(client)
    vendor_ids = [v["id"] for v in client.get("/api/vendors", params={"city": "Haldwani", "service_id": service_id(client, "plumber"), "area": "Kathgodam", "page_size": 50}).json()["items"]]
    assert len(vendor_ids) == 3
    client.patch(f"/api/admin/vendors/{vendor_ids[0]}/status", headers=auth(admin), json={"approval_status": "suspended"})
    try:
        customer = register(client)
        r = client.post(
            "/api/payments/test-order",
            headers=auth(customer["token"]),
            json={"purpose": "contact_unlock", **_plumber_scope(client, area="Kathgodam")},
        )
        assert r.status_code == 409
        assert "Only 2" in r.json()["detail"]
    finally:
        client.patch(f"/api/admin/vendors/{vendor_ids[0]}/status", headers=auth(admin), json={"approval_status": "approved"})


def test_repeat_purchase_does_not_charge_for_already_unlocked_providers(client):
    customer = register(client)
    first = _order_and_confirm(client, customer["token"], **_plumber_scope(client))
    client.post("/api/unlocks", headers=auth(customer["token"]), json={"payment_id": first["id"]})
    # Gaulapar has exactly 3 plumbers, all unlocked now: a second order must be refused, not charged.
    r = client.post("/api/payments/test-order", headers=auth(customer["token"]), json={"purpose": "contact_unlock", **_plumber_scope(client)})
    assert r.status_code == 409
    assert "already unlocked" in r.json()["detail"]


def test_unlock_applied_twice_is_idempotent(client):
    customer = register(client)
    paid = _order_and_confirm(client, customer["token"], **_plumber_scope(client, area="Kathgodam"))
    first = client.post("/api/unlocks", headers=auth(customer["token"]), json={"payment_id": paid["id"]})
    second = client.post("/api/unlocks", headers=auth(customer["token"]), json={"payment_id": paid["id"]})
    assert first.status_code == 200 and second.status_code == 200
    assert {v["id"] for v in first.json()["unlocked_vendors"]} == {v["id"] for v in second.json()["unlocked_vendors"]}


def test_confirming_payment_twice_does_not_double_succeed(client):
    customer = register(client)
    order = client.post("/api/payments/test-order", headers=auth(customer["token"]), json={"purpose": "contact_unlock", **_plumber_scope(client, area="Mukhani")}).json()
    a = client.post("/api/payments/test-confirm", headers=auth(customer["token"]), json={"payment_id": order["id"]})
    b = client.post("/api/payments/test-confirm", headers=auth(customer["token"]), json={"payment_id": order["id"]})
    assert a.json()["provider_payment_id"] == b.json()["provider_payment_id"]


def test_unpaid_order_cannot_unlock(client):
    customer = register(client)
    order = client.post("/api/payments/test-order", headers=auth(customer["token"]), json={"purpose": "contact_unlock", **_plumber_scope(client, area="Nainital Road")}).json()
    r = client.post("/api/unlocks", headers=auth(customer["token"]), json={"payment_id": order["id"]})
    assert r.status_code == 409


def test_another_customer_cannot_use_or_confirm_someones_payment(client):
    owner = register(client)
    intruder = register(client)
    order = client.post("/api/payments/test-order", headers=auth(owner["token"]), json={"purpose": "contact_unlock", **_plumber_scope(client, area="Bhotia Padav")}).json()
    confirm = client.post("/api/payments/test-confirm", headers=auth(intruder["token"]), json={"payment_id": order["id"]})
    assert confirm.status_code == 404
    unlock = client.post("/api/unlocks", headers=auth(intruder["token"]), json={"payment_id": order["id"]})
    assert unlock.status_code == 404


def test_customer_cannot_see_contacts_of_providers_they_did_not_unlock(client):
    buyer = register(client)
    other = register(client)
    paid = _order_and_confirm(client, buyer["token"], **_plumber_scope(client, area="Haldwani Bazaar"))
    body = client.post("/api/unlocks", headers=auth(buyer["token"]), json={"payment_id": paid["id"]}).json()
    unlocked_id = body["unlocked_vendors"][0]["id"]
    r = client.get(f"/api/vendors/{unlocked_id}/contact", headers=auth(other["token"]))
    assert r.status_code == 403


def test_vendor_role_cannot_buy_contact_unlocks(client):
    vendor = register(client, role="vendor")
    r = client.post("/api/payments/test-order", headers=auth(vendor["token"]), json={"purpose": "contact_unlock", **_plumber_scope(client)})
    assert r.status_code == 403
