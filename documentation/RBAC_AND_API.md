# LogiSense Intelligence – RBAC Matrix & REST API Reference

## 1. Hierarchical Role-Based Access Control (RBAC)

| Role Code | Scope & Authority | Key Restrictions |
| --- | --- | --- |
| `SUPER_ADMIN` | Full platform access, user/role CRUD, ML model approval/activation, system thresholds, system health, audit logs | Created ONLY via `manage.py bootstrap_logisense`, never via public registration |
| `OPERATIONS_MANAGER` | Regional shipment monitoring, assignments, warehouse oversight, delay alerts, predictions, route/zone intelligence | Cannot manage users/roles, cannot deploy ML models, cannot edit system thresholds |
| `FLEET_MANAGER` | Vehicles CRUD, availability, route assignments, fleet utilization, fuel/cost & route intelligence | Cannot upload datasets, train/deploy ML models, or manage user accounts |
| `WAREHOUSE_MANAGER` | Scoped to `assigned_warehouse`; inbound/outbound shipment processing & dispatch bottleneck monitoring | Cannot view unassigned warehouses or alter org-wide RBAC/ML models |
| `DELIVERY_AGENT` | Scoped strictly to `assigned_agent` shipments; updates pickup/OFD/delivered/failed statuses & POD | Cannot access other agents' assignments, org-wide analytics, fleet, or datasets |
| `DATA_ANALYST` | Dataset upload/cleaning, EDA, ML training & evaluation, prediction history, geospatial intelligence | Cannot activate/deploy ML models to production, cannot manage users or shipments |
| `CUSTOMER` | Self-service registration; creates shipment requests, tracks own shipments, views ETAs, submits feedback/complaints | Strictly isolated from other customers' shipments, internal staff/fleet/warehouse data, and ML/admin APIs |

## 2. Core REST API Endpoints (`/api/v1/`)

- **Auth & Users**: `POST /accounts/auth/login/`, `POST /accounts/auth/logout/`, `POST /accounts/auth/register/`, `POST /accounts/auth/refresh/`, `GET/PATCH /accounts/auth/me/`, `POST /accounts/auth/forgot-password/`, `POST /accounts/auth/reset-password/`, `CRUD /accounts/users/`
- **RBAC & Orgs**: `GET /rbac/permissions/`, `CRUD /rbac/roles/`, `CRUD /organizations/companies/`, `CRUD /organizations/regions/`, `CRUD /organizations/branches/`
- **Operations**: `CRUD /warehouses/`, `GET /warehouses/<id>/performance/`, `CRUD /fleet/vehicles/`, `GET /fleet/vehicles/utilization/`, `CRUD /fleet/agents/`, `CRUD /shipments/`, `GET /shipments/track/<tracking_id>/`, `POST /shipments/<id>/update_status/`, `POST /shipments/<id>/assign/`, `CRUD /shipments/feedback/`, `CRUD /deliveries/`, `CRUD /routes/list/`, `GET/POST /routes/intelligence/`
- **Data Science & ML**: `CRUD /datasets/`, `GET /datasets/<id>/preview/`, `POST /datasets/<id>/preprocess/`, `GET /datasets/<id>/explore/`, `GET /predictions/models/`, `POST /predictions/models/<id>/activate/`, `POST /predictions/train/`, `POST /predictions/predict-time/`, `POST /predictions/predict-delay/`, `GET /predictions/history/`, `GET/PATCH /predictions/thresholds/`
- **Analytics, Alerts & Audit**: `GET /analytics/dashboard/`, `GET /analytics/high-risk-zones/`, `GET /analytics/performance/`, `GET /analytics/export/?export_format=csv|xlsx|pdf`, `GET /analytics/system-health/`, `CRUD /notifications/feed/`, `CRUD /notifications/alerts/`, `GET /audit/`
