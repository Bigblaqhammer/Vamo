"""Maps. Google when keys are set (most accurate), free OpenStreetMap search otherwise."""
import math
import os
import requests

KEY = os.getenv("GOOGLE_SERVER_KEY", "")
CONTACT = os.getenv("OSM_CONTACT", "set-OSM_CONTACT@example.com")


def suggest(text, session_token):
    """Google address suggestions, Portugal only (Places API New)."""
    r = requests.post("https://places.googleapis.com/v1/places:autocomplete", timeout=8,
                      headers={"X-Goog-Api-Key": KEY},
                      json={"input": text, "includedRegionCodes": ["pt"], "sessionToken": session_token})
    r.raise_for_status()
    return [{"id": s["placePrediction"]["placeId"], "text": s["placePrediction"]["text"]["text"]}
            for s in r.json().get("suggestions", []) if "placePrediction" in s]


def route(from_place, to_place):
    """Road distance, time and line (Google Routes API)."""
    r = requests.post("https://routes.googleapis.com/directions/v2:computeRoutes", timeout=8,
                      headers={"X-Goog-Api-Key": KEY,
                               "X-Goog-FieldMask": "routes.distanceMeters,routes.duration,routes.polyline.encodedPolyline"},
                      json={"origin": {"placeId": from_place}, "destination": {"placeId": to_place},
                            "travelMode": "DRIVE"})
    r.raise_for_status()
    best = r.json()["routes"][0]
    return best.get("distanceMeters", 0), int(best["duration"].rstrip("s")), best["polyline"]["encodedPolyline"]


def osm_search(text):
    """Public Nominatim: fine for testing only. No autocomplete, 1 search per second."""
    r = requests.get("https://nominatim.openstreetmap.org/search", timeout=8,
                     params={"format": "jsonv2", "countrycodes": "pt", "limit": 5, "q": text},
                     headers={"User-Agent": f"Vamo/1.0 ({CONTACT})"})
    r.raise_for_status()
    return [{"id": f"osm:{float(x['lat']):.6f},{float(x['lon']):.6f}", "text": x["display_name"][:200]}
            for x in r.json()]


def point(place):
    """Turn 'osm:lat,lon' into [lat, lon], or None."""
    try:
        lat, lon = (float(v) for v in str(place)[4:].split(","))
    except ValueError:
        return None
    if not str(place).startswith("osm:") or not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return [lat, lon]


def straight_line_m(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return round(12_742_000 * math.asin(math.sqrt(h)))
