# LogiSense Intelligence – Supply Chain & Delivery Optimization Intelligence Platform

An enterprise-grade full-stack logistics, shipment orchestration, route intelligence, and predictive machine learning platform built with **React + Vite + Tailwind CSS**, **Django + Django REST Framework + JWT**, **MySQL 8.0** (with SQLite support for local dev/testing), and **Scikit-learn + XGBoost + Leaflet / OpenStreetMap**.

## Key Capabilities

- **7-Role Hierarchical RBAC**: Super Admin, Operations Manager, Fleet Manager, Warehouse Manager, Delivery Agent, Data Analyst, and Customer — enforced at every backend API endpoint and record queryset.
- **Full Shipment Lifecycle**: 11 operational statuses, unique `LGS-*` tracking IDs, timestamped `ShipmentEvent` audit history, agent/vehicle assignments, proof of delivery, and customer feedback/complaints.
- **Real Machine Learning Pipelines (Zero Data Leakage)**:
  - **Delivery Time Prediction (Regression)**: Compares Linear Regression, Random Forest, Gradient Boosting, and XGBoost with calibrated 80% empirical residual uncertainty bounds.
  - **Delivery Delay Prediction (Classification)**: Compares Logistic Regression, Decision Tree, Random Forest, and XGBoost with F1-calibrated thresholds and risk tiers.
  - **High-Risk Delivery Zone Detection**: K-Means macro-zone clustering + DBSCAN spatial hotspot detection rendered on interactive OpenStreetMap/Leaflet maps.
  - **Route Intelligence**: Planned vs actual corridor efficiency scoring and OSRM / Haversine routing comparison.
- **Dataset & ML Model Lifecycle**: Safe CSV/Excel upload, missing value & IQR outlier profiling, versioned cleaning, EDA charts, model training, evaluation comparison, and Super Admin approval/activation.
- **Reporting & Auditability**: Live CSV, Excel (`.xlsx`), and PDF exports, operational exception alerts, login history, account lockout protection, and immutable `AuditLog` tracking.

---

## Quick Start (Local Development)

### 1. Environment Configuration
Copy `.env.example` to `.env` and configure your database and secrets:
```bash
cp .env.example .env
```
For MySQL 8.0 primary database, execute `scripts/mysql_setup.sql` in MySQL and set `DB_ENGINE=mysql` in `.env`. For quick local evaluation without MySQL running, set `DB_ENGINE=sqlite`.

### 2. Generate Benchmark Dataset & Train ML Pipelines
*(Note: The included `synthetic_logistics_shipments.csv` is a clearly labeled synthetic benchmark dataset for development and ML training.)*
```bash
python data_science/run_all_pipelines.py
```

### 3. Backend Setup & Bootstrap
```bash
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py bootstrap_logisense --seed-demo
python manage.py runserver 8000
```
*Note: The initial Super Admin account is created strictly by `bootstrap_logisense` from environment variables (`BOOTSTRAP_SUPERADMIN_EMAIL` / `BOOTSTRAP_SUPERADMIN_PASSWORD`) and never via public registration.*

### 4. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 5. Run Automated Tests
```bash
pytest tests/ -v
```

---

## Development-Only Demo Credentials

*(Created only when running `bootstrap_logisense --seed-demo` for local evaluation)*

| Role | Email | Password |
| --- | --- | --- |
| Super Admin | `superadmin@logisense.io` | `LogiSense@Admin2026!` |
| Operations Manager | `ops.manager@logisense.io` | `LogiSense@Demo2026!` |
| Fleet Manager | `fleet.manager@logisense.io` | `LogiSense@Demo2026!` |
| Warehouse Manager | `warehouse.manager@logisense.io` | `LogiSense@Demo2026!` |
| Delivery Agent | `agent.one@logisense.io` | `LogiSense@Demo2026!` |
| Data Analyst | `data.analyst@logisense.io` | `LogiSense@Demo2026!` |
| Customer | `customer@logisense.io` | `LogiSense@Demo2026!` |

---

## Documentation
- [Architecture, Database Schema & ML Methodology](documentation/ARCHITECTURE_AND_SCHEMA.md)
- [RBAC Matrix & REST API Reference](documentation/RBAC_AND_API.md)
