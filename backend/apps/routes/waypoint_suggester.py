"""Alternative midpoint waypoint generator for corridor comparison."""


def suggest_midpoint_waypoint(origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float) -> tuple[float, float]:
    mid_lat = round((float(origin_lat) + float(dest_lat)) / 2.0 + 0.35, 4)
    mid_lon = round((float(origin_lon) + float(dest_lon)) / 2.0 - 0.35, 4)
    return mid_lat, mid_lon
