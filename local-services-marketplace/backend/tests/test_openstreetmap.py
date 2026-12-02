import httpx

from app.routes import services as service_routes
from app.services import openstreetmap
from app.services.openstreetmap import (
    NOMINATIM_REVERSE_URL,
    USER_AGENT,
    OpenStreetMapLookupError,
    find_nearest_landmark,
)


def _clear_lookup_cache(monkeypatch):
    monkeypatch.setattr(openstreetmap, "_cache", {})
    monkeypatch.setattr(openstreetmap, "_next_request_at", 0.0)


def test_reverse_lookup_returns_nearest_named_place_and_identifies_application(monkeypatch):
    _clear_lookup_cache(monkeypatch)
    captured = {}

    def fake_get(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return httpx.Response(
            200,
            json={
                "name": "Clock Tower",
                "display_name": "Clock Tower, Haldwani, India",
            },
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr("app.services.openstreetmap.httpx.get", fake_get)

    landmark = find_nearest_landmark(29.2, 79.5, "hi")

    assert landmark == "Clock Tower"
    assert captured["url"] == NOMINATIM_REVERSE_URL
    assert captured["headers"]["User-Agent"] == USER_AGENT
    assert captured["params"]["lat"] == 29.2
    assert captured["params"]["lon"] == 79.5
    assert captured["params"]["format"] == "jsonv2"
    assert captured["params"]["accept-language"] == "hi"
    assert captured["params"]["layer"] == "poi,address"


def test_reverse_lookup_uses_address_when_nominatim_has_no_place_name(monkeypatch):
    _clear_lookup_cache(monkeypatch)
    monkeypatch.setattr(
        "app.services.openstreetmap.httpx.get",
        lambda url, **kwargs: httpx.Response(
            200,
            json={"display_name": "Main Street, Haldwani, India"},
            request=httpx.Request("GET", url),
        ),
    )

    assert find_nearest_landmark(29.2, 79.5, "en") == "Main Street, Haldwani, India"


def test_reverse_lookup_returns_none_when_no_address_is_found(monkeypatch):
    _clear_lookup_cache(monkeypatch)
    monkeypatch.setattr(
        "app.services.openstreetmap.httpx.get",
        lambda url, **kwargs: httpx.Response(
            200,
            json={},
            request=httpx.Request("GET", url),
        ),
    )

    assert find_nearest_landmark(29.2, 79.5, "en") is None


def test_reverse_lookup_raises_on_nominatim_api_failure(monkeypatch):
    _clear_lookup_cache(monkeypatch)
    monkeypatch.setattr(
        "app.services.openstreetmap.httpx.get",
        lambda url, **kwargs: httpx.Response(
            429,
            json={"error": "rate limited"},
            request=httpx.Request("GET", url),
        ),
    )

    try:
        find_nearest_landmark(29.2, 79.5, "en")
    except OpenStreetMapLookupError:
        pass
    else:
        raise AssertionError("Expected Nominatim lookup failure.")


def test_location_landmark_endpoint_returns_lookup_result(client, monkeypatch):
    monkeypatch.setattr(
        service_routes,
        "find_nearest_landmark",
        lambda latitude, longitude, language: "Clock Tower",
    )

    response = client.post(
        "/api/services/locations/landmark",
        json={"latitude": 29.2, "longitude": 79.5, "language": "en"},
    )

    assert response.status_code == 200
    assert response.json() == {"landmark": "Clock Tower"}
