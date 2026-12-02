import threading
import time

import httpx

NOMINATIM_REVERSE_URL = "https://nominatim.openstreetmap.org/reverse"
USER_AGENT = "SewaSetuLocalServicesMarketplace/0.1"
CACHE_TTL_SECONDS = 24 * 60 * 60
REQUEST_INTERVAL_SECONDS = 1.0

_request_lock = threading.Lock()
_cache: dict[tuple[float, float, str], tuple[float, str | None]] = {}
_next_request_at = 0.0


class OpenStreetMapLookupError(Exception):
    """Raised when OpenStreetMap Nominatim cannot provide a reliable response."""


def find_nearest_landmark(latitude: float, longitude: float, language: str) -> str | None:
    global _next_request_at

    cache_key = (round(latitude, 5), round(longitude, 5), language)
    with _request_lock:
        cached = _cache.get(cache_key)
        if cached and cached[0] > time.monotonic():
            return cached[1]

        delay = _next_request_at - time.monotonic()
        if delay > 0:
            time.sleep(delay)

        _next_request_at = time.monotonic() + REQUEST_INTERVAL_SECONDS
        try:
            response = httpx.get(
                NOMINATIM_REVERSE_URL,
                params={
                    "lat": latitude,
                    "lon": longitude,
                    "format": "jsonv2",
                    "zoom": 18,
                    "addressdetails": 1,
                    "namedetails": 1,
                    "layer": "poi,address",
                    "accept-language": language,
                },
                headers={"User-Agent": USER_AGENT},
                timeout=5.0,
            )
            response.raise_for_status()
        except httpx.RequestError as exc:
            raise OpenStreetMapLookupError("Nominatim request failed.") from exc
        except httpx.HTTPStatusError as exc:
            raise OpenStreetMapLookupError("Nominatim returned an error.") from exc

        try:
            payload = response.json()
        except ValueError as exc:
            raise OpenStreetMapLookupError("Nominatim returned invalid JSON.") from exc

        if not isinstance(payload, dict):
            raise OpenStreetMapLookupError("Nominatim returned an invalid response.")

        landmark = payload.get("name")
        if not isinstance(landmark, str) or not landmark.strip():
            names = payload.get("namedetails")
            landmark = names.get("name") if isinstance(names, dict) else None
        if not isinstance(landmark, str) or not landmark.strip():
            landmark = payload.get("display_name")
        if not isinstance(landmark, str) or not landmark.strip():
            landmark = None
        else:
            landmark = landmark.strip()

        _cache[cache_key] = (time.monotonic() + CACHE_TTL_SECONDS, landmark)
        return landmark
