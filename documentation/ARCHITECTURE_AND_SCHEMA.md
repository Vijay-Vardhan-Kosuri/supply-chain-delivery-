# LogiSense Intelligence – Architecture, Database Schema & ML Methodology

## 1. Modular Full-Stack Architecture

- **Frontend (`frontend/`)**: React 18 + Vite + Tailwind CSS + React Router DOM + Axios + Lucide React + Recharts + React-Leaflet (OpenStreetMap) + React Hook Form + Zod.
- **Backend (`backend/`)**: Django + Django REST Framework + SimpleJWT (access & refresh token rotation + blacklisting) + Django Filter + PyMySQL (MySQL 8.0 primary, SQLite dev/test fallback).
- **Data Science & ML (`data_science/`)**: Pandas, NumPy, Scikit-learn, XGBoost, Joblib, Geospatial Haversine & OSRM routing client.

## 2. Normalized Relational Database Schema

| App | Tables | Key Relationships & Indexes |
| --- | --- | --- |
| `accounts` | `User`, `LoginHistory`, `PasswordResetToken` | `email` unique index, FKs to `Role`, `Organization`, `Branch`, `Region`, `Warehouse` |
| `rbac` | `Permission`, `Role`, `UserRole` | `codename` unique, `Role.code` unique, M2M `Role <-> Permission` |
| `organizations` | `Organization`, `Region`, `Branch` | `Organization -> Region -> Branch` hierarchy |
| `warehouses` | `Warehouse` | FK to `Organization`, `Region`, `Branch`, geo coords, capacity & processing metrics |
| `fleet` | `Vehicle`, `DeliveryAgent` | `DeliveryAgent` 1:1 `User`, FK to `Vehicle`, `Region`, `Warehouse` |
| `shipments` | `CustomerProfile`, `Shipment`, `ShipmentEvent`, `ShipmentAssignment`, `CustomerFeedback` | Indexed on `tracking_id`, `(status, created_at)`, `(origin_region, destination_region)`, `(is_delayed, created_at)` |
| `deliveries` | `DeliveryRecord` | 1:1 `Shipment`, FKs to `DeliveryAgent`, `Vehicle`, `scheduled_date` |
| `routes` | `DeliveryRoute`, `RouteStop` | `route_code` unique, ordered `RouteStop` stops linked to `Shipment` |
| `datasets` | `Dataset`, `DatasetVersion` | Versioned CSV/Excel storage with JSON quality & cleaning reports |
| `predictions` | `MLModel`, `ModelTrainingRun`, `PredictionRecord`, `SystemThresholdConfig` | Lifecycle state machine (`TRAINED -> EVALUATED -> APPROVED -> ACTIVE -> INACTIVE`) |
| `notifications` | `Notification`, `OperationalAlert` | In-app notifications & acknowledgable/resolvable operational alerts |
| `audit` | `AuditLog` | Indexed on `(resource_type, created_at)` and `(action, created_at)` |

## 3. Machine Learning Methodology & Anti-Leakage Controls

### Zero Data Leakage Guarantee
Both regression and classification pipelines enforce strict pre-dispatch feature isolation (`data_science/feature_engineering/features.py`):
- **Allowed Inputs**: `route_distance_km`, `haversine_km`, `weight_kg`, `log_weight_kg`, `volume_cm3`, `warehouse_processing_hrs`, `previous_attempts`, `dispatch_hour`, `dispatch_dayofweek`, `dispatch_month`, `is_weekend`, `is_peak_hour`, `is_inter_region`, `historical_corridor_delay_rate` (computed via chronological expanding window shifted by 1), `expected_duration_hrs`, `origin_region`, `destination_region`, `priority`, `vehicle_type`, `weather_condition`, `traffic_level`.
- **Excluded Post-Delivery Targets**: `actual_duration_hrs`, `actual_route_km`, `delivery_timestamp`, `delivery_status`, `is_delayed`.
- **Splitting Strategy**: Chronological 80/20 split ordered by `dispatch_timestamp` so future telemetry never leaks into training.

### Delivery Time Prediction (Regression)
- Compares `LinearRegression`, `RandomForestRegressor`, `GradientBoostingRegressor`, and `XGBRegressor` on MAE, RMSE, and $R^2$.
- **Calibrated Uncertainty**: Computes empirical 10th and 90th percentile test residuals (`residual_q10_hrs`, `residual_q90_hrs`) to report an honest 80% empirical prediction interval.

### Delivery Delay Prediction (Classification)
- Compares `LogisticRegression`, `DecisionTreeClassifier`, `RandomForestClassifier`, and `XGBClassifier` on Accuracy, Precision, Recall, F1-score, ROC-AUC, and Confusion Matrix.
- **Threshold Calibration**: Optimizes classification probability threshold on F1-score grid and anchors `Low Risk`, `Medium Risk`, and `High Risk` cutoffs.

### High-Risk Zone Clustering & Route Efficiency
- **Zone Detection**: `KMeans` macro-clusters + `DBSCAN` (Haversine metric) hotspot clustering. Risk Score = `100 * (0.50 * delay_rate + 0.35 * failure_rate + 0.15 * normalized_volume)`.
- **Route Efficiency**: Evaluates planned vs actual detour overhead, delay frequency, and delivery success rate with optional OSRM geometry and transparent Haversine fallback.
