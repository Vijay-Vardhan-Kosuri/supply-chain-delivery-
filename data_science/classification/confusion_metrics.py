"""Confusion matrix summary extractor for binary delay classifiers."""


def summarize_confusion_counts(tn: int, fp: int, fn: int, tp: int) -> dict:
    total = max(1, tn + fp + fn + tp)
    fpr = round(fp / max(1, fp + tn), 4)
    fnr = round(fn / max(1, fn + tp), 4)
    return {"total": total, "false_positive_rate": fpr, "false_negative_rate": fnr}
