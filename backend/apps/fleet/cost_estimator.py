"""Fleet fuel consumption and transportation cost calculator."""


def estimate_trip_fuel_cost(
    distance_km: float,
    fuel_efficiency_km_per_l: float,
    fuel_cost_per_liter: float = 96.0,
) -> dict:
    if distance_km <= 0 or fuel_efficiency_km_per_l <= 0:
        return {"fuel_liters": 0.0, "estimated_cost": 0.0, "cost_per_km": 0.0}
    liters = round(distance_km / fuel_efficiency_km_per_l, 2)
    cost = round(liters * fuel_cost_per_liter, 2)
    return {
        "fuel_liters": liters,
        "estimated_cost": cost,
        "cost_per_km": round(cost / distance_km, 2),
    }
