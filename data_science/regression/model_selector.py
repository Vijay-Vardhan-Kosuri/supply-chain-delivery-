"""RMSE-based candidate regression model selector."""


def select_best_regressor(comparison_rows: list[dict]) -> dict | None:
    if not comparison_rows:
        return None
    return min(comparison_rows, key=lambda r: float(r.get("rmse_hrs", float("inf"))))
