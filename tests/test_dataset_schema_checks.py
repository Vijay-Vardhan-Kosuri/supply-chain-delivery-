from apps.datasets.schema_checks import compute_completeness_pct, is_allowed_dataset_file


def test_dataset_file_safety_and_completeness():
    assert is_allowed_dataset_file("shipments.csv") is True
    assert is_allowed_dataset_file("report.xlsx") is True
    assert is_allowed_dataset_file("payload.py") is False
    assert compute_completeness_pct(100, 10, 50) == 95.0
