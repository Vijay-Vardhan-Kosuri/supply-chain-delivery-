"""OSRM endpoint URL builder and polyline coordinate converter."""


def build_osrm_driving_url(base_url: str, origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float) -> str:
    clean_base = (base_url or "https://router.project-osrm.org").rstrip("/")
    return f"{clean_base}/route/v1/driving/{origin_lon},{origin_lat};{dest_lon},{dest_lat}?overview=full&geometries=geojson"


def geojson_to_leaflet_coords(coords: list) -> list[list[float]]:
    return [[float(c[1]), float(c[0])] for c in (coords or []) if len(c) >= 2]
