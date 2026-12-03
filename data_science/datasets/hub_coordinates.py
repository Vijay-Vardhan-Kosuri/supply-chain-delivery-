"""Reference hub coordinate catalog for Indian logistics corridors."""

INDIAN_LOGISTICS_HUBS = {
    "DEL-HUB-01": {"city": "Delhi NCR", "region": "North", "lat": 28.6139, "lon": 77.2090},
    "MUM-HUB-01": {"city": "Mumbai", "region": "West", "lat": 19.0760, "lon": 72.8777},
    "BLR-HUB-01": {"city": "Bengaluru", "region": "South", "lat": 12.9716, "lon": 77.5946},
    "CHE-HUB-01": {"city": "Chennai", "region": "South", "lat": 13.0827, "lon": 80.2707},
    "HYD-HUB-01": {"city": "Hyderabad", "region": "South", "lat": 17.3850, "lon": 78.4867},
    "KOL-HUB-01": {"city": "Kolkata", "region": "East", "lat": 22.5726, "lon": 88.3639},
}


def get_hub_metadata(code: str) -> dict | None:
    return INDIAN_LOGISTICS_HUBS.get((code or "").upper())
