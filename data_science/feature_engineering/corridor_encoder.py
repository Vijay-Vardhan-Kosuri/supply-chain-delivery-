"""Region corridor key formatter and inter-region indicator."""


def make_corridor_key(origin_region: str, destination_region: str) -> str:
    return f"{(origin_region or 'Unknown').strip()}->{(destination_region or 'Unknown').strip()}"


def is_inter_region_lane(origin_region: str, destination_region: str) -> int:
    return int((origin_region or "").strip() != (destination_region or "").strip())
