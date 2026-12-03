import pandas as pd
from data_science.preprocessing.outlier_iqr import detect_iqr_outliers


def test_detect_iqr_outliers():
    s = pd.Series([10, 12, 11, 13, 12, 11, 500])
    res = detect_iqr_outliers(s)
    assert res["outlier_count"] == 1
