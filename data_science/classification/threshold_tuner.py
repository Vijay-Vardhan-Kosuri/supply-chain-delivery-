"""F1-score probability threshold calibration for delay classification."""

import numpy as np
from sklearn.metrics import f1_score


def find_optimal_f1_threshold(y_true, y_probs, low: float = 0.25, high: float = 0.75, steps: int = 21) -> tuple[float, float]:
    best_th = 0.5
    best_f1 = -1.0
    for th in np.linspace(low, high, steps):
        preds = (np.asarray(y_probs) >= th).astype(int)
        score = float(f1_score(y_true, preds, zero_division=0))
        if score > best_f1:
            best_f1 = score
            best_th = float(th)
    return round(best_th, 3), round(best_f1, 4)
