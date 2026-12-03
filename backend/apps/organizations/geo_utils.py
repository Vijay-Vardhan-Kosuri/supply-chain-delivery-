"""Regional branch proximity and bounding-box validation utilities."""

from data_science.geospatial.route_analyzer import haversine_km


def is_valid_coordinate(lat: float, lon: float) -> bool:
    return -90.0 <= float(lat) <= 90.0 and -180.0 <= float(lon) <= 180.0


def find_nearest_branch(lat: float, lon: float, branches) -> dict | None:
    best = None
    best_dist = float("inf")
    for br in branches:
        dist = haversine_km(lat, lon, br.latitude, br.longitude)
        if dist < best_dist:
            best_dist = dist
            best = {"branch_code": br.code, "branch_name": br.name, "distance_km": dist}
    return best
