# LogiSense ML Pipeline Validation Protocol

1. **Zero Data Leakage**: Feature matrices include only pre-dispatch attributes; post-delivery outcomes are excluded via `LEAKAGE_COLUMNS`.
2. **Chronological Splitting**: Historical records are ordered by `dispatch_timestamp` before 80/20 train-test evaluation.
3. **Calibrated Uncertainty**: Regression prediction ranges use empirical 10th-to-90th percentile test residuals.
4. **Threshold Calibration**: Delay classifier cutoffs are tuned via F1 optimization on chronological validation splits.
