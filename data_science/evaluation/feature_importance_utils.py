"""Normalize and rank model feature importances."""


def normalize_feature_importances(names: list[str], raw_weights: list[float], top_n: int = 15) -> list[dict]:
    total = float(sum(abs(float(w)) for w in raw_weights)) or 1.0
    items = [{"feature": str(n), "importance": round(abs(float(w)) / total, 4)} for n, w in zip(names, raw_weights)]
    items.sort(key=lambda x: x["importance"], reverse=True)
    return items[:top_n]
