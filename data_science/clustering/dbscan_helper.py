"""Haversine epsilon conversion helper for DBSCAN spatial clustering."""


def km_to_haversine_radians(eps_km: float, earth_radius_km: float = 6371.0) -> float:
    return float(eps_km) / earth_radius_km
