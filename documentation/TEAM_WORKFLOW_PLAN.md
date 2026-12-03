# LogiSense Intelligence — 3-Developer Git Workflow, PR & Commit Plan

This guide splits **LogiSense Intelligence** into **106 Pull Requests** and **125 atomic commits** organized into individual execution tables for each of the **3 developers**. Each developer creates feature branches from `main` using their own GitHub identity, makes atomic commits, and opens PRs for peer review.

### Standard Workflow Per Developer
```bash
git config user.name "Your Name"
git config user.email "your-github-email@example.com"
git checkout main && git pull origin main
git checkout -b <branch-name>
git add <target-files>
git commit -m "<commit-message>"
git push -u origin <branch-name>
```

---

## Developer 1 — Backend Architecture, Auth, RBAC & Core Logistics APIs (32 PRs | 39 Commits)

| PR # | Branch | PR Title | Target Files | Atomic Commit Message(s) |
| --- | --- | --- | --- | --- |
| PR #001 | `chore/repo-foundation` | Initialize repository ignore rules and env template | `.gitignore`, `.env.example` | `chore(repo): add .gitignore and .env.example configuration template` |
| PR #002 | `feat/mysql-init-script` | Add MySQL 8.0 database and privilege setup script | `scripts/mysql_setup.sql` | `feat(db): add MySQL 8.0 UTF8MB4 schema initialization script` |
| PR #003 | `feat/django-core-config` | Configure Django entrypoint, WSGI, and PyMySQL driver | `backend/manage.py`, `backend/requirements.txt`, `backend/config/__init__.py`, `backend/config/wsgi.py` | 1. `chore(backend): add Python dependencies in backend/requirements.txt`<br>2. `feat(config): wire PyMySQL driver and Django manage.py entrypoint` |
| PR #004 | `feat/django-settings-jwt` | Configure DRF, SimpleJWT, CORS, and DB engine toggle | `backend/config/settings.py` | `feat(settings): configure JWT rotation, CORS, password validators, and DB_ENGINE toggle` |
| PR #005 | `feat/audit-logging-app` | Implement immutable AuditLog model and exception handler | `backend/apps/audit/__init__.py`, `backend/apps/audit/apps.py`, `backend/apps/audit/models.py`, `backend/apps/audit/exceptions.py` | 1. `feat(audit): create indexed AuditLog model for security and operational events`<br>2. `feat(audit): add log_audit helper, IP extractor, and custom DRF exception handler` |
| PR #006 | `feat/audit-api-endpoint` | Expose read-only AuditLog API endpoint | `backend/apps/audit/urls.py` | `feat(audit): add filterable AuditLogListView gated by audit.view permission` |
| PR #007 | `feat/rbac-models` | Design Permission, Role, and UserRole RBAC schema | `backend/apps/rbac/__init__.py`, `backend/apps/rbac/apps.py`, `backend/apps/rbac/models.py` | `feat(rbac): implement Permission, Role hierarchy, and UserRole assignment models` |
| PR #008 | `feat/rbac-drf-permissions` | Build backend RBAC permission evaluators and decorators | `backend/apps/rbac/permissions.py` | `feat(rbac): implement HasRBACPermission, require_permissions, and Super Admin guard` |
| PR #009 | `feat/rbac-management-api` | Add Role & Permission CRUD endpoints | `backend/apps/rbac/urls.py` | `feat(rbac): add RoleListCreateView, RoleDetailView, and PermissionListView` |
| PR #010 | `feat/organizations-hierarchy` | Create Organization, Region, and Branch models and APIs | `backend/apps/organizations/__init__.py`, `backend/apps/organizations/apps.py`, `backend/apps/organizations/models.py`, `backend/apps/organizations/urls.py` | 1. `feat(orgs): add Organization, Region, and Branch relational models`<br>2. `feat(orgs): register ViewSets with Super Admin write protection` |
| PR #011 | `feat/accounts-user-model` | Implement User, LoginHistory, and PasswordResetToken models | `backend/apps/accounts/__init__.py`, `backend/apps/accounts/apps.py`, `backend/apps/accounts/models.py` | `feat(accounts): create custom User model with lockout tracking and LoginHistory` |
| PR #012 | `feat/accounts-serializers` | Add user public, customer register, and admin serializers | `backend/apps/accounts/serializers.py` | `feat(accounts): add CustomerRegisterSerializer enforcing password validation` |
| PR #013 | `feat/accounts-auth-views` | Build JWT Login, Logout, Customer Register & Password Reset APIs | `backend/apps/accounts/views.py`, `backend/apps/accounts/urls.py` | 1. `feat(auth): implement LoginView with 5-attempt lockout and audit logging`<br>2. `feat(auth): add RegisterCustomerView restricted strictly to CUSTOMER role`<br>3. `feat(auth): add forgot/reset password, login history, and admin user management endpoints` |
| PR #014 | `feat/api-root-routing` | Mount root API v1 URL routing and health endpoint | `backend/config/urls.py` | `feat(urls): wire /api/v1/health/ and all domain app routers` |
| PR #015 | `feat/warehouse-models` | Implement Warehouse model with capacity utilization | `backend/apps/warehouses/__init__.py`, `backend/apps/warehouses/apps.py`, `backend/apps/warehouses/models.py` | `feat(warehouses): add Warehouse model for fulfillment, sortation, and cross-dock hubs` |
| PR #016 | `feat/warehouse-api-scoping` | Add WarehouseViewSet with hub scoping and bottleneck stats | `backend/apps/warehouses/urls.py` | `feat(warehouses): scope Warehouse Managers to assigned hub and add performance action` |
| PR #017 | `feat/fleet-vehicle-agent-models` | Create Vehicle and DeliveryAgent models | `backend/apps/fleet/__init__.py`, `backend/apps/fleet/apps.py`, `backend/apps/fleet/models.py` | `feat(fleet): add Vehicle fuel/capacity specs and DeliveryAgent profile model` |
| PR #018 | `feat/fleet-utilization-api` | Implement Vehicle & Agent ViewSets and fleet utilization | `backend/apps/fleet/urls.py` | `feat(fleet): add fleet utilization breakdown by vehicle type and status` |
| PR #019 | `feat/shipment-lifecycle-models` | Define Shipment, Event, Assignment, CustomerProfile & Feedback | `backend/apps/shipments/__init__.py`, `backend/apps/shipments/apps.py`, `backend/apps/shipments/models.py` | 1. `feat(shipments): add 11-status Shipment model with composite DB indexes`<br>2. `feat(shipments): add ShipmentEvent audit timeline and CustomerFeedback models` |
| PR #020 | `feat/shipment-serializers` | Build ShipmentSerializer and CustomerSafeShipmentSerializer | `backend/apps/shipments/serializers.py` | `feat(shipments): add Haversine auto-distance computation and customer-safe field masking` |
| PR #021 | `feat/shipment-role-scoping` | Implement ShipmentViewSet with 7-role queryset isolation | `backend/apps/shipments/views.py`, `backend/apps/shipments/urls.py` | `feat(shipments): enforce role-scoped shipment visibility across Agent, Warehouse, Ops, and Customer` |
| PR #022 | `feat/shipment-status-transitions` | Add atomic update_status endpoint with role transition guards | `backend/apps/shipments/views.py` | `feat(shipments): restrict Agent/Warehouse status transitions and log ShipmentEvents` |
| PR #023 | `fix/shipment-prefetch-refresh` | Fix stale event prefetch cache after status/assignment updates | `backend/apps/shipments/views.py` | `fix(shipments): re-fetch shipment queryset before serializing updated events` |
| PR #024 | `fix/customer-shipment-create` | Allow Customer accounts to create shipment requests safely | `backend/apps/shipments/views.py` | `fix(shipments): use ShipmentSerializer on create and strip internal assignment fields for customers` |
| PR #025 | `feat/shipment-track-and-feedback` | Add tracking_id lookup and customer complaint escalation | `backend/apps/shipments/views.py` | `feat(shipments): add /track/<tracking_id>/ lookup and auto-alert on customer complaints` |
| PR #026 | `feat/deliveries-app` | Implement DeliveryRecord model and scoped schedule API | `backend/apps/deliveries/__init__.py`, `backend/apps/deliveries/apps.py`, `backend/apps/deliveries/models.py`, `backend/apps/deliveries/urls.py` | `feat(deliveries): add daily delivery schedule tracking and POD verification API` |
| PR #027 | `feat/notifications-alerts-models` | Create Notification and OperationalAlert models | `backend/apps/notifications/__init__.py`, `backend/apps/notifications/apps.py`, `backend/apps/notifications/models.py` | `feat(notifications): add in-app Notification and OperationalAlert exception models` |
| PR #028 | `feat/notifications-alerts-api` | Add alert acknowledge/resolve workflow and mark-read APIs | `backend/apps/notifications/urls.py` | `feat(notifications): add acknowledge and resolve actions with audit logging` |
| PR #029 | `feat/bootstrap-rbac-catalog` | Implement RBAC permission catalog and 7-role matrix | `backend/apps/rbac/management/commands/bootstrap_logisense.py` | `feat(bootstrap): seed 36 granular permissions and 7 system roles` |
| PR #030 | `feat/bootstrap-superadmin-env` | Add env-driven Super Admin bootstrap and 8 regional hubs | `backend/apps/rbac/management/commands/bootstrap_logisense.py` | `feat(bootstrap): create initial Super Admin from env vars and seed 8 regional hubs` |
| PR #031 | `feat/bootstrap-demo-operations` | Add --seed-demo flag for sample shipments, fleet & agents | `backend/apps/rbac/management/commands/bootstrap_logisense.py` | `feat(bootstrap): seed 120 labeled sample shipments, routes, and demo role accounts` |
| PR #032 | `test/rbac-and-shipment-tests` | Add pytest suite for auth, RBAC isolation, and lifecycle | `pytest.ini`, `tests/conftest.py`, `tests/test_rbac_and_auth.py`, `tests/test_shipments_and_lifecycle.py` | 1. `test(rbac): verify customer-only public signup and 403 boundaries across all 7 roles`<br>2. `test(shipments): verify creation, tracking isolation, assignment, and status lifecycle` |

---

## Developer 2 — Data Science, ML Pipelines, Geospatial & Analytics APIs (28 PRs | 37 Commits)

| PR # | Branch | PR Title | Target Files | Atomic Commit Message(s) |
| --- | --- | --- | --- | --- |
| PR #033 | `feat/ds-package-init` | Scaffold data_science modular package layout | `data_science/__init__.py`, `data_science/*/__init__.py` | `chore(ds): initialize data_science module packages` |
| PR #034 | `feat/synthetic-dataset-generator` | Create labeled synthetic multi-corridor logistics dataset generator | `data_science/datasets/generate_dataset.py` | 1. `feat(ds): define 12 Indian hub coordinates and vehicle speed/cost profiles`<br>2. `feat(ds): generate 3,500-row chronological synthetic benchmark dataset with metadata` |
| PR #035 | `feat/leakage-free-features` | Implement leakage-free pre-dispatch feature engineering | `data_science/feature_engineering/features.py` | 1. `feat(ml): implement vectorized Haversine and temporal dispatch features`<br>2. `feat(ml): add chronological expanding-window corridor delay rate with leakage guard` |
| PR #036 | `feat/data-validation-cleaning` | Build dataset validation, IQR outlier profiling & cleaning | `data_science/preprocessing/pipeline.py` | 1. `feat(preprocessing): implement validate_and_profile_dataset with missing/duplicate/IQR stats`<br>2. `feat(preprocessing): add clean_logistics_dataset and ColumnTransformer builder` |
| PR #037 | `feat/regression-time-pipeline` | Implement delivery time regression and residual calibration | `data_science/regression/train_time_model.py` | 1. `feat(ml-reg): evaluate Linear, RandomForest, GradientBoosting, and XGBoost regressors`<br>2. `feat(ml-reg): calibrate 80% empirical prediction intervals from test residuals` |
| PR #038 | `feat/classification-delay-pipeline` | Implement delivery delay classification & F1 threshold tuning | `data_science/classification/train_delay_model.py` | 1. `feat(ml-cls): compare Logistic, DecisionTree, RandomForest, and XGBoost classifiers`<br>2. `feat(ml-cls): optimize decision threshold on validation F1 and derive risk cutoffs` |
| PR #039 | `feat/clustering-zone-detection` | Build K-Means and DBSCAN high-risk delivery zone detection | `data_science/clustering/zone_detection.py` | `feat(ml-cluster): detect high-risk zones and spatial incident hotspots with documented risk formula` |
| PR #040 | `feat/geospatial-route-analyzer` | Build Haversine/OSRM route analyzer and master runner CLI | `data_science/geospatial/route_analyzer.py`, `data_science/run_all_pipelines.py` | 1. `feat(geo): add fetch_osrm_route with graceful offline corridor fallback`<br>2. `feat(ds): add run_all_pipelines.py end-to-end training CLI` |
| PR #041 | `feat/routes-models` | Create DeliveryRoute and RouteStop relational models | `backend/apps/routes/__init__.py`, `backend/apps/routes/apps.py`, `backend/apps/routes/models.py` | `feat(routes): add DeliveryRoute and ordered RouteStop models` |
| PR #042 | `feat/routes-intelligence-api` | Build Route CRUD, OSRM geometry action & RouteIntelligenceView | `backend/apps/routes/urls.py` | `feat(routes): expose corridor efficiency report and alternative waypoint comparison API` |
| PR #043 | `feat/datasets-models` | Create Dataset and DatasetVersion models | `backend/apps/datasets/__init__.py`, `backend/apps/datasets/apps.py`, `backend/apps/datasets/models.py` | `feat(datasets): add versioned Dataset and DatasetVersion metadata models` |
| PR #044 | `feat/datasets-safe-upload` | Implement secure CSV/Excel upload with validation | `backend/apps/datasets/urls.py` | `feat(datasets): enforce .csv/.xlsx/.xls whitelist, 25MB cap, and schema quality profiling` |
| PR #045 | `feat/datasets-preview-clean-eda` | Add dataset preview, versioned preprocessing & EDA endpoints | `backend/apps/datasets/urls.py` | 1. `feat(datasets): add /preview/ and /preprocess/ version creation actions`<br>2. `feat(datasets): add /explore/ EDA aggregation by priority, region, weather, and duration` |
| PR #046 | `feat/predictions-models` | Create MLModel, TrainingRun, PredictionRecord & ThresholdConfig | `backend/apps/predictions/__init__.py`, `backend/apps/predictions/apps.py`, `backend/apps/predictions/models.py` | `feat(predictions): add ML model registry, training run history, and threshold config` |
| PR #047 | `feat/ml-inference-service` | Implement Joblib artifact loading and leakage-free inference | `backend/apps/predictions/services.py` | 1. `feat(ml-svc): implement predict_delivery_time with empirical 80% uncertainty bounds`<br>2. `feat(ml-svc): implement predict_delay_risk with explainable factors and calibrated cutoffs` |
| PR #048 | `feat/ml-lifecycle-api` | Add ML model approval, activation, deactivation & train APIs | `backend/apps/predictions/urls.py` | `feat(ml-api): enforce Super Admin gating on model approve/activate/deactivate` |
| PR #049 | `feat/prediction-endpoints-alerts` | Wire /predict-time/, /predict-delay/, history & high-risk alerts | `backend/apps/predictions/urls.py` | `feat(ml-api): log PredictionRecord entries and emit OperationalAlerts for High Risk` |
| PR #050 | `feat/analytics-dashboard-api` | Build role-scoped MasterDashboardView KPI & chart aggregations | `backend/apps/analytics/__init__.py`, `backend/apps/analytics/apps.py`, `backend/apps/analytics/urls.py` | `feat(analytics): compute live DB KPIs, status distribution, trends, and regional stats` |
| PR #051 | `fix/analytics-ops-manager-scope` | Fix national Operations Manager queryset scoping in analytics | `backend/apps/analytics/urls.py` | `fix(analytics): allow Operations Managers without assigned_region to query all regions` |
| PR #052 | `feat/analytics-zones-performance` | Add HighRiskZonesView and PerformanceMonitoringView | `backend/apps/analytics/urls.py` | `feat(analytics): serve K-Means/DBSCAN zone reports and documented agent/vehicle/hub KPIs` |
| PR #053 | `feat/analytics-exports-health` | Implement CSV/XLSX/PDF exports & Super Admin SystemHealthView | `backend/apps/analytics/urls.py` | 1. `feat(reports): add ReportLab PDF, OpenPyXL XLSX, and CSV streaming export`<br>2. `feat(health): add DB connectivity and ML artifact presence health check` |
| PR #054 | `feat/bootstrap-ml-registry` | Register pre-trained ML artifacts and benchmark dataset | `backend/apps/rbac/management/commands/bootstrap_logisense.py` | `feat(bootstrap): auto-register synthetic benchmark dataset and active ML models` |
| PR #055 | `test/ml-apis-and-dataset-tests` | Add pytest suite for ML predictions, zones, routes & upload | `tests/test_ml_and_datasets.py` | `test(ml): validate regression intervals, delay classification, and .py upload rejection` |
| PR #056 | `test/dashboards-exports-leakage` | Add tests for all 7 role dashboards, exports & anti-leakage | `tests/test_dashboards_and_exports.py` | `test(analytics): verify all 7 role dashboards, CSV/XLSX/PDF exports, and feature disjointness` |
| PR #057 | `fix/test-unique-registration-email` | Use unique generated email in registration integration test | `tests/test_rbac_and_auth.py` | `fix(tests): generate unique client email for idempotent test execution` |
| PR #058 | `chore/pytest-marker-config` | Register custom django_db pytest marker | `pytest.ini` | `chore(tests): configure pytest.ini testpaths and django_db marker` |
| PR #059 | `perf/model-artifact-cache` | Verify mtime-based model cache invalidation on retrain | `backend/apps/predictions/services.py` | `perf(ml-svc): cache loaded Joblib pipelines keyed by file mtime` |
| PR #060 | `docs/ml-and-schema-docs` | Document relational schema, anti-leakage & ML methodology | `documentation/ARCHITECTURE_AND_SCHEMA.md` | `docs(architecture): document normalized DB tables, feature isolation, and calibration` |

---

## Developer 3 — Frontend UI/UX, Role Dashboards, Maps & Documentation (46 PRs | 49 Commits)

| PR # | Branch | PR Title | Target Files | Atomic Commit Message(s) |
| --- | --- | --- | --- | --- |
| PR #061 | `chore/frontend-vite-setup` | Initialize React + Vite + Tailwind CSS configuration | `frontend/package.json`, `frontend/vite.config.js`, `frontend/tailwind.config.js`, `frontend/postcss.config.js` | `chore(frontend): configure Vite, React 18, Tailwind CSS, and API proxy` |
| PR #062 | `feat/frontend-base-styles` | Configure typography, Leaflet CSS, and base design tokens | `frontend/index.html`, `frontend/src/styles/index.css`, `frontend/src/main.jsx` | `feat(ui): load Inter/JetBrains Mono fonts and configure base theme styles` |
| PR #063 | `feat/axios-jwt-client` | Implement Axios client with auto JWT refresh & error parser | `frontend/src/services/api.js` | `feat(api): add Bearer interceptor, single-flight token refresh, and extractApiError` |
| PR #064 | `feat/auth-toast-contexts` | Build AuthContext and ToastContext providers | `frontend/src/contexts/AuthContext.jsx`, `frontend/src/contexts/ToastContext.jsx` | 1. `feat(auth-ctx): manage JWT session, permissions helpers, and role checks`<br>2. `feat(toast): add global success/error/info notification toast system` |
| PR #065 | `feat/ui-design-primitives` | Create reusable enterprise UI components | `frontend/src/components/UI.jsx` | `feat(components): add PageHeader, KpiCard, StatusBadge, RiskBadge, Modal, Card, and empty/loading states` |
| PR #066 | `feat/leaflet-map-component` | Build reusable OpenStreetMap / React-Leaflet LogisticsMap | `frontend/src/components/LogisticsMap.jsx` | `feat(map): support shipment markers, route polylines, K-Means zones, and DBSCAN hotspots` |
| PR #067 | `feat/route-guards-and-shell` | Implement ProtectedRoute, PermissionRoute & fixed AppShell | `frontend/src/routes/ProtectedRoute.jsx`, `frontend/src/layouts/AppShell.jsx` | 1. `feat(routing): block unauthorized URL access with PermissionRoute`<br>2. `feat(layout): build Delhivery-inspired fixed sidebar, sticky topbar, and responsive drawer` |
| PR #068 | `feat/auth-pages-and-profile` | Build Login, Customer Register, Password Reset, Profile & 403 | `frontend/src/pages/AuthPages.jsx` | 1. `feat(auth-ui): implement Zod-validated Login and Customer-only Register views`<br>2. `feat(auth-ui): add password reset flow, profile editor, and 403 Unauthorized screen` |
| PR #069 | `feat/shipments-table-filters` | Build Shipments table with search, status filter & pagination | `frontend/src/modules/ShipmentsModule.jsx` | `feat(shipments-ui): add paginated shipment table with search and status filters` |
| PR #070 | `feat/shipments-create-modal` | Add Create Shipment modal with city coordinate presets | `frontend/src/modules/ShipmentsModule.jsx` | `feat(shipments-ui): build Create Shipment modal with hub coordinate presets` |
| PR #071 | `feat/shipments-timeline-map-modal` | Add Shipment detail modal with Leaflet route map & timeline | `frontend/src/modules/ShipmentsModule.jsx` | `feat(shipments-ui): render live corridor polyline and timestamped ShipmentEvents` |
| PR #072 | `feat/shipments-status-assign-modals` | Implement status update, resource assignment & feedback modals | `frontend/src/modules/ShipmentsModule.jsx` | `feat(shipments-ui): wire status update, agent/vehicle assign, and customer feedback forms` |
| PR #073 | `feat/shipment-tracking-page` | Build dedicated Shipment Tracking lookup page | `frontend/src/modules/ShipmentsModule.jsx` | `feat(tracking): add /tracking search page with map and milestone timeline` |
| PR #074 | `feat/delivery-operations-view` | Implement Delivery Operations schedule and POD status page | `frontend/src/modules/OperationsModules.jsx` | `feat(deliveries-ui): display scheduled windows, assigned agents, and POD flags` |
| PR #075 | `feat/route-management-view` | Build Route Management table and interactive corridor map | `frontend/src/modules/OperationsModules.jsx` | `feat(routes-ui): display planned vs actual distances and corridor map preview` |
| PR #076 | `feat/fleet-management-view` | Build Fleet Management KPIs, vehicle registration & availability | `frontend/src/modules/OperationsModules.jsx` | `feat(fleet-ui): add vehicle KPI cards, registration modal, and availability selector` |
| PR #077 | `feat/warehouse-management-view` | Implement Warehouse hub occupancy and bottleneck cards | `frontend/src/modules/OperationsModules.jsx` | `feat(warehouses-ui): display hub occupancy progress bars and bottleneck risk badges` |
| PR #078 | `feat/delivery-agents-view` | Build Delivery Agents roster and workload view | `frontend/src/modules/OperationsModules.jsx` | `feat(agents-ui): display courier roster, assigned vehicles, and active workload` |
| PR #079 | `feat/user-management-ui` | Implement Super Admin User Management table & modal | `frontend/src/modules/ManagementModules.jsx` | `feat(admin-ui): add user creation and activate/deactivate toggle controls` |
| PR #080 | `feat/role-permissions-ui` | Build Role & Permissions matrix explorer | `frontend/src/modules/ManagementModules.jsx` | `feat(rbac-ui): render 7-role hierarchy and assigned permission codenames` |
| PR #081 | `feat/organization-branches-ui` | Implement Organization & Branch network management view | `frontend/src/modules/ManagementModules.jsx` | `feat(orgs-ui): display enterprise entities, region counts, and branch table` |
| PR #082 | `feat/notifications-alerts-ui` | Build Notifications & Operational Alerts center | `frontend/src/modules/ManagementModules.jsx` | `feat(alerts-ui): add alert resolution workflow and personal notification read actions` |
| PR #083 | `feat/audit-logs-ui` | Implement Security & Audit Logs viewer | `frontend/src/modules/ManagementModules.jsx` | `feat(audit-ui): display actor, action badge, resource, and timestamp trail` |
| PR #084 | `feat/reports-export-ui` | Build CSV, Excel (.xlsx), and PDF download center | `frontend/src/modules/ManagementModules.jsx` | `feat(reports-ui): wire blob file downloads for CSV, XLSX, and PDF exports` |
| PR #085 | `feat/system-settings-ui` | Build Super Admin threshold config & system health panel | `frontend/src/modules/ManagementModules.jsx` | `feat(settings-ui): add risk/bottleneck threshold editor and live health KPIs` |
| PR #086 | `feat/app-router-wiring` | Wire all 23 module routes under PermissionRoute guards | `frontend/src/App.jsx` | `feat(router): connect all 23 module routes under PermissionRoute guards` |
| PR #087 | `feat/master-dashboard-filters` | Build MasterDashboard filter toolbar (status, region, hub, dates) | `frontend/src/dashboards/RoleDashboards.jsx` | `feat(dashboard): add role-aware operational filter toolbar` |
| PR #088 | `feat/dashboard-kpi-and-charts` | Implement KPI grid, AreaChart trends & status PieChart | `frontend/src/dashboards/RoleDashboards.jsx` | `feat(dashboard): wire Recharts volume/delay area chart and lifecycle pie chart` |
| PR #089 | `feat/dashboard-role-panels` | Add distinct executive panels for all 7 roles | `frontend/src/dashboards/RoleDashboards.jsx` | `feat(dashboard): render role-specific KPI cards, model registry, and hub capacity bars` |
| PR #090 | `feat/dashboard-geospatial-map` | Integrate live Leaflet shipment distribution map on dashboard | `frontend/src/dashboards/RoleDashboards.jsx` | `feat(dashboard): display regional bar comparison and OpenStreetMap shipment markers` |
| PR #091 | `feat/delivery-time-prediction-ui` | Build Delivery Time Prediction calculator & interval display | `frontend/src/modules/IntelligenceModules.jsx` | `feat(intel-ui): build regression input form, calibrated 80% range card, and model benchmark chart` |
| PR #092 | `feat/delay-risk-prediction-ui` | Build Delivery Delay Risk predictor & confusion matrix | `frontend/src/modules/IntelligenceModules.jsx` | `feat(intel-ui): render delay probability, risk badge, action guidance, and classifier metrics` |
| PR #093 | `feat/route-intelligence-ui` | Implement Route Intelligence comparator & corridor rankings | `frontend/src/modules/IntelligenceModules.jsx` | `feat(intel-ui): visualize primary vs alternative waypoint polylines and corridor efficiency table` |
| PR #094 | `feat/high-risk-zones-ui` | Build High-Risk Delivery Zones cluster map & risk table | `frontend/src/modules/IntelligenceModules.jsx` | `feat(intel-ui): plot K-Means zone circles and DBSCAN incident hotspots on Leaflet` |
| PR #095 | `feat/performance-analytics-ui` | Build Performance Analytics page with documented KPI formulas | `frontend/src/modules/IntelligenceModules.jsx` | `feat(analytics-ui): display agent SLA, vehicle fuel cost, and documented calculation formulas` |
| PR #096 | `feat/dataset-management-ui` | Implement Dataset upload modal, quality cards & preview | `frontend/src/modules/DataScienceModules.jsx` | `feat(ds-ui): build CSV/Excel multipart uploader, synthetic label badge, and version preview` |
| PR #097 | `feat/data-exploration-ui` | Build Exploratory Data Analysis (EDA) charts page | `frontend/src/modules/DataScienceModules.jsx` | `feat(ds-ui): render delay rate by region/weather, duration histogram, and priority table` |
| PR #098 | `feat/model-training-ui` | Implement ML Model Training launcher & run audit table | `frontend/src/modules/DataScienceModules.jsx` | `feat(ds-ui): add regression/classification training trigger and run audit table` |
| PR #099 | `feat/model-evaluation-ui` | Build Model Evaluation registry, feature importance & activation | `frontend/src/modules/DataScienceModules.jsx` | `feat(ds-ui): display model metrics, horizontal feature importance chart, and activate/deactivate controls` |
| PR #100 | `feat/prediction-history-ui` | Implement Prediction History audit table | `frontend/src/modules/DataScienceModules.jsx` | `feat(ds-ui): list logged time and delay predictions with risk badges` |
| PR #101 | `fix/vite-proxy-dev-ports` | Align Vite dev proxy & CORS origins for local multi-service dev | `frontend/vite.config.js`, `frontend/package.json`, `frontend/src/services/api.js`, `backend/config/settings.py` | `fix(dev): route /api requests through Vite proxy to backend port 8090` |
| PR #102 | `docs/rbac-and-api-reference` | Document 7-role RBAC matrix and REST API endpoints | `documentation/RBAC_AND_API.md` | `docs(api): document role scoping rules and all /api/v1/ endpoints` |
| PR #103 | `docs/readme-setup-guide` | Write comprehensive README with setup and demo accounts | `README.md` | `docs(readme): add full local and production setup instructions and demo credentials` |
| PR #104 | `chore/production-build-check` | Verify Vite production bundle compilation | `frontend/package.json` | `test(build): verify clean npm run build across all 2,301 transformed modules` |
| PR #105 | `test/e2e-smoke-verification` | Verify live login, dashboard API & role endpoints end-to-end | `tests/test_dashboards_and_exports.py` | `test(e2e): verify authenticated dashboard and export workflows across roles` |
| PR #106 | `docs/team-workflow-roadmap` | Add 3-developer per-developer PR & commit tables | `documentation/TEAM_WORKFLOW_PLAN.md` | `docs(workflow): publish 106-PR 3-developer table roadmap` |

---

## Summary Totals

| Developer | Pull Requests | Atomic Commits |
| --- | --- | --- |
| **Developer 1** (Backend, Auth, RBAC & Core Logistics) | 32 PRs (PR #001 – PR #032) | 39 commits |
| **Developer 2** (Data Science, ML & Analytics APIs) | 28 PRs (PR #033 – PR #060) | 37 commits |
| **Developer 3** (Frontend UI, Dashboards, Maps & Docs) | 46 PRs (PR #061 – PR #106) | 49 commits |
| **Combined Total** | **106 PRs** | **125 commits** |
