import json
import os
import random
from datetime import timedelta
from pathlib import Path

import pandas as pd
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.datasets.models import Dataset, DatasetVersion
from apps.deliveries.models import DeliveryRecord
from apps.fleet.models import DeliveryAgent, Vehicle
from apps.notifications.models import Notification, OperationalAlert
from apps.organizations.models import Branch, Organization, Region
from apps.predictions.models import MLModel, ModelTrainingRun, PredictionRecord, SystemThresholdConfig
from apps.rbac.models import Permission, Role, UserRole
from apps.routes.models import DeliveryRoute, RouteStop
from apps.shipments.models import CustomerProfile, Shipment, ShipmentAssignment, ShipmentEvent
from apps.warehouses.models import Warehouse

PERMISSIONS_CATALOG = [
    # Shipments & Deliveries
    ("shipments.view", "View Shipments", "Shipments"),
    ("shipments.create", "Create Shipments", "Shipments"),
    ("shipments.edit", "Edit Shipments", "Shipments"),
    ("shipments.delete", "Delete Shipments", "Shipments"),
    ("shipments.assign", "Assign Agents & Vehicles", "Shipments"),
    ("shipments.update_status", "Update Shipment Status", "Shipments"),
    ("deliveries.view", "View Delivery Schedules", "Deliveries"),
    ("deliveries.manage", "Manage Delivery Schedules", "Deliveries"),
    # Fleet & Routes
    ("fleet.view", "View Fleet & Vehicles", "Fleet"),
    ("fleet.manage", "Manage Fleet & Vehicles", "Fleet"),
    ("agents.view", "View Delivery Agents", "Fleet"),
    ("agents.manage", "Manage Delivery Agents", "Fleet"),
    ("routes.view", "View Delivery Routes", "Routes"),
    ("routes.manage", "Manage Delivery Routes", "Routes"),
    # Warehouses & Organizations
    ("warehouses.view", "View Warehouses", "Warehouses"),
    ("warehouses.manage", "Manage Warehouses", "Warehouses"),
    ("organizations.view", "View Organizations & Branches", "Organizations"),
    ("organizations.manage", "Manage Organizations & Branches", "Organizations"),
    # Intelligence & Analytics
    ("predictions.run", "Run Delivery Time & Delay Predictions", "Intelligence"),
    ("intelligence.routes", "Access Route Intelligence", "Intelligence"),
    ("intelligence.zones", "Access High-Risk Zone Detection", "Intelligence"),
    ("analytics.view", "View Performance & Operational Analytics", "Analytics"),
    ("reports.export", "Export CSV/Excel/PDF Reports", "Analytics"),
    # Data Science & ML
    ("datasets.view", "View & Explore Datasets", "Data Science"),
    ("datasets.manage", "Upload & Preprocess Datasets", "Data Science"),
    ("ml.view", "View ML Models & Evaluation", "Data Science"),
    ("ml.train", "Train ML Models", "Data Science"),
    ("ml.deploy", "Approve & Deploy ML Models", "Data Science"),
    # Administration
    ("users.view", "View User Accounts", "Administration"),
    ("users.manage", "Manage User Accounts", "Administration"),
    ("roles.view", "View Roles & Permissions", "Administration"),
    ("roles.manage", "Configure Roles & Permissions", "Administration"),
    ("alerts.view", "View Operational Alerts", "Notifications"),
    ("alerts.manage", "Acknowledge & Resolve Alerts", "Notifications"),
    ("audit.view", "View Audit Logs", "Administration"),
    ("settings.manage", "Configure System Settings & Thresholds", "Administration"),
]

ROLE_MATRIX = {
    Role.SUPER_ADMIN: {
        "name": "Super Admin",
        "level": 1,
        "desc": "Platform owner with unrestricted authority across operations, ML deployment, RBAC, and system settings.",
        "perms": [p[0] for p in PERMISSIONS_CATALOG],
    },
    Role.OPERATIONS_MANAGER: {
        "name": "Operations Manager",
        "level": 2,
        "desc": "Monitors regional delivery operations, delayed shipments, warehouse bottlenecks, and operational alerts.",
        "perms": [
            "shipments.view", "shipments.create", "shipments.edit", "shipments.assign", "shipments.update_status",
            "deliveries.view", "deliveries.manage", "fleet.view", "agents.view", "agents.manage",
            "routes.view", "routes.manage", "warehouses.view", "organizations.view",
            "predictions.run", "intelligence.routes", "intelligence.zones", "analytics.view",
            "reports.export", "alerts.view", "alerts.manage", "ml.view",
        ],
    },
    Role.FLEET_MANAGER: {
        "name": "Fleet & Route Manager",
        "level": 3,
        "desc": "Manages vehicle fleet, availability, route assignments, fuel/cost efficiency, and route intelligence.",
        "perms": [
            "shipments.view", "shipments.assign", "deliveries.view",
            "fleet.view", "fleet.manage", "agents.view", "routes.view", "routes.manage",
            "intelligence.routes", "analytics.view", "reports.export", "alerts.view",
        ],
    },
    Role.WAREHOUSE_MANAGER: {
        "name": "Warehouse Manager",
        "level": 4,
        "desc": "Manages assigned hub inbound/outbound shipments, processing status, bottlenecks, and dispatch schedules.",
        "perms": [
            "shipments.view", "shipments.update_status", "deliveries.view",
            "warehouses.view", "warehouses.manage", "analytics.view", "reports.export", "alerts.view",
        ],
    },
    Role.DELIVERY_AGENT: {
        "name": "Delivery Agent",
        "level": 5,
        "desc": "Executes assigned last-mile and linehaul deliveries, updates status, reports exceptions, and uploads POD.",
        "perms": [
            "shipments.view", "shipments.update_status", "deliveries.view", "routes.view",
        ],
    },
    Role.DATA_ANALYST: {
        "name": "Data Analyst",
        "level": 6,
        "desc": "Uploads and preprocesses datasets, explores delivery trends, trains candidate models, and evaluates metrics.",
        "perms": [
            "shipments.view", "predictions.run", "intelligence.routes", "intelligence.zones",
            "analytics.view", "reports.export", "datasets.view", "datasets.manage",
            "ml.view", "ml.train",
        ],
    },
    Role.CUSTOMER: {
        "name": "Customer / Client",
        "level": 7,
        "desc": "Creates shipment requests, tracks own shipments, views ETAs, and submits feedback or complaints.",
        "perms": [
            "shipments.view", "shipments.create",
        ],
    },
}


class Command(BaseCommand):
    help = "Bootstrap LogiSense RBAC permissions, roles, initial Super Admin, and realistic sample operational data."

    def add_arguments(self, parser):
        parser.add_argument("--seed-demo", action="store_true", help="Seed demo accounts & sample shipments for local development.")

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Bootstrapping LogiSense RBAC & core structure...")

        # 1. Permissions & Roles
        perm_map = {}
        for codename, name, module in PERMISSIONS_CATALOG:
            perm, _ = Permission.objects.update_or_create(
                codename=codename,
                defaults={"name": name, "module": module},
            )
            perm_map[codename] = perm

        role_map = {}
        for code, cfg in ROLE_MATRIX.items():
            role, _ = Role.objects.update_or_create(
                code=code,
                defaults={
                    "name": cfg["name"],
                    "description": cfg["desc"],
                    "hierarchy_level": cfg["level"],
                    "is_system_role": True,
                },
            )
            role.permissions.set([perm_map[c] for c in cfg["perms"]])
            role_map[code] = role

        # 2. Organization, Regions, Branches, Warehouses
        org, _ = Organization.objects.get_or_create(
            code="LGS-INDIA",
            defaults={
                "name": "LogiSense Express Network Pvt. Ltd.",
                "headquarters_city": "Gurugram",
                "contact_email": "ops@logisense.io",
                "contact_phone": "+91-124-400-9000",
            },
        )

        regions_data = [
            ("NORTH", "North", "Delhi NCR, Jaipur, Lucknow & Northern Corridor"),
            ("WEST", "West", "Mumbai, Pune, Ahmedabad & Western Corridor"),
            ("SOUTH", "South", "Bengaluru, Chennai, Hyderabad & Southern Corridor"),
            ("EAST", "East", "Kolkata, Patna, Guwahati & Eastern Corridor"),
        ]
        region_map = {}
        for rcode, rname, rdesc in regions_data:
            reg, _ = Region.objects.get_or_create(
                code=rcode,
                defaults={"organization": org, "name": rname, "description": rdesc},
            )
            region_map[rname] = reg

        hub_specs = [
            ("DEL-HUB-01", "Delhi NCR Mega Sortation Hub", "Delhi NCR", "North", 28.6139, 77.2090, "SORTATION", 9000, 6450, 1.4),
            ("MUM-HUB-01", "Mumbai Bhiwandi Fulfillment Hub", "Mumbai", "West", 19.0760, 72.8777, "FULFILLMENT", 8500, 7480, 2.6),
            ("BLR-HUB-01", "Bengaluru Nelamangala Hub", "Bengaluru", "South", 12.9716, 77.5946, "SORTATION", 7500, 5200, 1.5),
            ("CHE-HUB-01", "Chennai Sriperumbudur Hub", "Chennai", "South", 13.0827, 80.2707, "CROSS_DOCK", 6000, 3900, 1.3),
            ("HYD-HUB-01", "Hyderabad Shamshabad Hub", "Hyderabad", "South", 17.3850, 78.4867, "FULFILLMENT", 6500, 4100, 1.4),
            ("KOL-HUB-01", "Kolkata Dankuni Dispatch Hub", "Kolkata", "East", 22.5726, 88.3639, "SORTATION", 5500, 4890, 3.2),
            ("PUN-HUB-01", "Pune Chakan Logistics Center", "Pune", "West", 18.5204, 73.8567, "LAST_MILE", 4500, 2900, 1.6),
            ("PAT-HUB-01", "Patna Bihta Regional Hub", "Patna", "East", 25.5941, 85.1376, "LAST_MILE", 3500, 3120, 3.4),
        ]
        warehouse_map = {}
        for code, name, city, reg_name, lat, lon, wtype, cap, occ, proc_hrs in hub_specs:
            reg = region_map[reg_name]
            branch, _ = Branch.objects.get_or_create(
                code=f"BR-{code[:3]}",
                defaults={
                    "organization": org,
                    "region": reg,
                    "name": f"{city} Regional Branch",
                    "city": city,
                    "latitude": lat,
                    "longitude": lon,
                },
            )
            wh, _ = Warehouse.objects.get_or_create(
                code=code,
                defaults={
                    "organization": org,
                    "region": reg,
                    "branch": branch,
                    "name": name,
                    "warehouse_type": wtype,
                    "city": city,
                    "latitude": lat,
                    "longitude": lon,
                    "capacity_units": cap,
                    "current_occupancy_units": occ,
                    "avg_processing_hrs": proc_hrs,
                },
            )
            warehouse_map[code] = wh

        # 3. Initial Super Admin from env vars (never via public registration)
        sa_email = os.getenv("BOOTSTRAP_SUPERADMIN_EMAIL", "superadmin@logisense.io").strip().lower()
        sa_pass = os.getenv("BOOTSTRAP_SUPERADMIN_PASSWORD", "LogiSense@Admin2026!")
        sa_name = os.getenv("BOOTSTRAP_SUPERADMIN_NAME", "Vikramaditya Rao (Super Admin)")

        sa_user, created = User.objects.get_or_create(
            email=sa_email,
            defaults={
                "full_name": sa_name,
                "phone": "+91-98100-00001",
                "primary_role": role_map[Role.SUPER_ADMIN],
                "organization": org,
                "is_staff": True,
                "is_superuser": True,
                "is_active": True,
            },
        )
        if created:
            sa_user.set_password(sa_pass)
            sa_user.save()
        UserRole.objects.get_or_create(user=sa_user, role=role_map[Role.SUPER_ADMIN])

        SystemThresholdConfig.objects.get_or_create(key="default")

        # 4. Register synthetic benchmark dataset & pre-trained ML artifacts
        self._register_ml_assets(sa_user)

        if options.get("seed_demo"):
            self._seed_demo_operations(org, region_map, warehouse_map, role_map, sa_user)

        self.stdout.write(self.style.SUCCESS("LogiSense bootstrap completed successfully."))

    def _register_ml_assets(self, admin_user):
        ds_csv = Path(settings.DATA_SCIENCE_DIR) / "datasets" / "synthetic_logistics_shipments.csv"
        if ds_csv.exists() and not Dataset.objects.filter(name="LogiSense Synthetic Logistics Benchmark").exists():
            df = pd.read_csv(ds_csv)
            q_rep_path = Path(settings.ML_MODELS_DIR) / "dataset_quality_report.json"
            q_rep = json.loads(q_rep_path.read_text()) if q_rep_path.exists() else {"row_count": len(df), "column_count": len(df.columns), "quality_score": 100.0}
            ds = Dataset.objects.create(
                name="LogiSense Synthetic Logistics Benchmark",
                description="Clearly labeled synthetic multi-corridor logistics dataset (3,500 records) for ML benchmarking & pipeline validation.",
                source_type="SYNTHETIC_BENCHMARK",
                is_synthetic=True,
                file_format="csv",
                current_version=1,
                row_count=len(df),
                column_count=len(df.columns),
                quality_score=q_rep.get("quality_score", 100.0),
                status="VALIDATED",
                uploaded_by=admin_user,
            )
            DatasetVersion.objects.create(
                dataset=ds,
                version_number=1,
                file_path=str(ds_csv),
                original_filename="synthetic_logistics_shipments.csv",
                file_size_bytes=ds_csv.stat().st_size,
                row_count=len(df),
                column_count=len(df.columns),
                quality_report=q_rep,
                created_by=admin_user,
            )
        else:
            ds = Dataset.objects.first()

        reg_rep_path = Path(settings.ML_MODELS_DIR) / "regression_evaluation_report.json"
        if reg_rep_path.exists() and not MLModel.objects.filter(task_type="REGRESSION").exists():
            rep = json.loads(reg_rep_path.read_text())
            best = next((m for m in rep["models_compared"] if m["model_name"] == rep["best_model"]), rep["models_compared"][0])
            reg_model = MLModel.objects.create(
                name="Delivery Time Predictor",
                algorithm=rep["best_model"],
                task_type="REGRESSION",
                version="1.0.0",
                artifact_path=rep["artifact_path"],
                training_dataset=ds,
                metrics={
                    "mae_hrs": best["mae_hrs"],
                    "rmse_hrs": best["rmse_hrs"],
                    "r2_score": best["r2_score"],
                    "residual_q10_hrs": rep["uncertainty_calibration"]["residual_q10_hrs"],
                    "residual_q90_hrs": rep["uncertainty_calibration"]["residual_q90_hrs"],
                },
                feature_importance=best.get("feature_importance", []),
                comparison_results=rep["models_compared"],
                evaluation_report=rep,
                deployment_status="ACTIVE",
                is_active=True,
                trained_by=admin_user,
                approved_by=admin_user,
            )
            ModelTrainingRun.objects.create(
                ml_model=reg_model,
                dataset=ds,
                task_type="REGRESSION",
                status="COMPLETED",
                train_rows=rep["train_rows"],
                test_rows=rep["test_rows"],
                best_algorithm=rep["best_model"],
                metrics_summary=reg_model.metrics,
                triggered_by=admin_user,
            )

        cls_rep_path = Path(settings.ML_MODELS_DIR) / "classification_evaluation_report.json"
        if cls_rep_path.exists() and not MLModel.objects.filter(task_type="CLASSIFICATION").exists():
            rep = json.loads(cls_rep_path.read_text())
            best = next((m for m in rep["models_compared"] if m["model_name"] == rep["best_model"]), rep["models_compared"][0])
            cls_model = MLModel.objects.create(
                name="Delivery Delay Risk Classifier",
                algorithm=rep["best_model"],
                task_type="CLASSIFICATION",
                version="1.0.0",
                artifact_path=rep["artifact_path"],
                training_dataset=ds,
                metrics={
                    "accuracy": best["accuracy"],
                    "precision": best["precision"],
                    "recall": best["recall"],
                    "f1_score": best["f1_score"],
                    "roc_auc": best["roc_auc"],
                    "calibrated_threshold": best["calibrated_threshold"],
                    "confusion_matrix": best["confusion_matrix"],
                },
                feature_importance=best.get("feature_importance", []),
                comparison_results=rep["models_compared"],
                evaluation_report=rep,
                deployment_status="ACTIVE",
                is_active=True,
                trained_by=admin_user,
                approved_by=admin_user,
            )
            ModelTrainingRun.objects.create(
                ml_model=cls_model,
                dataset=ds,
                task_type="CLASSIFICATION",
                status="COMPLETED",
                train_rows=rep["train_rows"],
                test_rows=rep["test_rows"],
                best_algorithm=rep["best_model"],
                metrics_summary=cls_model.metrics,
                triggered_by=admin_user,
            )

    def _seed_demo_operations(self, org, region_map, warehouse_map, role_map, sa_user):
        demo_accounts = [
            ("ops.manager@logisense.io", "Ananya Sharma", Role.OPERATIONS_MANAGER, None, None),
            ("fleet.manager@logisense.io", "Rajesh Kulkarni", Role.FLEET_MANAGER, None, None),
            ("warehouse.manager@logisense.io", "Suresh Menon", Role.WAREHOUSE_MANAGER, None, warehouse_map["MUM-HUB-01"]),
            ("agent.one@logisense.io", "Arjun Verma", Role.DELIVERY_AGENT, region_map["North"], warehouse_map["DEL-HUB-01"]),
            ("agent.two@logisense.io", "Karthik Nair", Role.DELIVERY_AGENT, region_map["South"], warehouse_map["BLR-HUB-01"]),
            ("data.analyst@logisense.io", "Dr. Meera Iyer", Role.DATA_ANALYST, None, None),
            ("customer@logisense.io", "Priya Deshmukh", Role.CUSTOMER, None, None),
        ]

        demo_users = {}
        for email, name, role_code, reg, wh in demo_accounts:
            u, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "full_name": name,
                    "phone": "+91-98200-11223",
                    "primary_role": role_map[role_code],
                    "organization": org,
                    "assigned_region": reg,
                    "assigned_warehouse": wh,
                    "is_active": True,
                },
            )
            if created:
                u.set_password("LogiSense@Demo2026!")
                u.save()
            UserRole.objects.get_or_create(user=u, role=role_map[role_code])
            demo_users[email] = u

        CustomerProfile.objects.get_or_create(
            user=demo_users["customer@logisense.io"],
            defaults={"company_name": "Apex Retail Pvt Ltd", "default_city": "Mumbai", "default_address": "Andheri East, Mumbai 400069"},
        )

        # Vehicles
        vehicle_specs = [
            ("DL-01-LG-4401", "Heavy Linehaul", "North", warehouse_map["DEL-HUB-01"], 16000, 4.5, "ON_ROUTE"),
            ("MH-04-LG-8812", "Light Truck", "West", warehouse_map["MUM-HUB-01"], 3500, 9.2, "ON_ROUTE"),
            ("KA-01-LG-3320", "Cargo Van", "South", warehouse_map["BLR-HUB-01"], 850, 14.5, "AVAILABLE"),
            ("WB-02-LG-1905", "Light Truck", "East", warehouse_map["KOL-HUB-01"], 3200, 8.8, "ON_ROUTE"),
            ("DL-03-LG-7710", "Two-Wheeler", "North", warehouse_map["DEL-HUB-01"], 25, 42.0, "AVAILABLE"),
            ("TN-09-LG-5518", "Cargo Van", "South", warehouse_map["CHE-HUB-01"], 900, 13.8, "MAINTENANCE"),
        ]
        vehicles = []
        for reg_no, vtype, reg_name, wh, cap, eff, st in vehicle_specs:
            v, _ = Vehicle.objects.get_or_create(
                registration_number=reg_no,
                defaults={
                    "organization": org,
                    "region": region_map[reg_name],
                    "home_warehouse": wh,
                    "vehicle_type": vtype,
                    "capacity_kg": cap,
                    "fuel_efficiency_km_per_l": eff,
                    "status": st,
                },
            )
            vehicles.append(v)

        agent1, _ = DeliveryAgent.objects.get_or_create(
            user=demo_users["agent.one@logisense.io"],
            defaults={
                "agent_code": "AGT-001",
                "region": region_map["North"],
                "home_warehouse": warehouse_map["DEL-HUB-01"],
                "assigned_vehicle": vehicles[0],
                "license_number": "DL-2021-889102",
                "availability_status": "ON_DELIVERY",
            },
        )
        agent2, _ = DeliveryAgent.objects.get_or_create(
            user=demo_users["agent.two@logisense.io"],
            defaults={
                "agent_code": "AGT-002",
                "region": region_map["South"],
                "home_warehouse": warehouse_map["BLR-HUB-01"],
                "assigned_vehicle": vehicles[2],
                "license_number": "KA-2022-441209",
                "availability_status": "AVAILABLE",
            },
        )

        if Shipment.objects.count() >= 40:
            return

        # Seed 120 realistic shipments directly from the synthetic dataset
        ds_csv = Path(settings.DATA_SCIENCE_DIR) / "datasets" / "synthetic_logistics_shipments.csv"
        if ds_csv.exists():
            df = pd.read_csv(ds_csv).tail(120).reset_index(drop=True)
            now = timezone.now()
            wh_list = list(warehouse_map.values())
            agents = [agent1, agent2]
            customer_user = demo_users["customer@logisense.io"]

            for idx, row in df.iterrows():
                orig_wh = warehouse_map.get(row["origin_hub"], wh_list[0])
                dest_wh = warehouse_map.get(row["destination_hub"], wh_list[1])
                orig_reg = region_map.get(row["origin_region"], region_map["North"])
                dest_reg = region_map.get(row["destination_region"], region_map["West"])

                created_offset = timedelta(days=int((120 - idx) / 5), hours=idx % 12)
                dispatch_dt = now - created_offset
                exp_hrs = float(row["expected_duration_hrs"])
                act_hrs = float(row["actual_duration_hrs"])

                # Mix live active statuses for recent 25 shipments
                if idx >= 98:
                    st = ["In Transit", "Out for Delivery", "At Origin Hub", "Pickup Scheduled", "Delayed", "At Destination Hub"][idx % 6]
                    delivered_at = None
                    actual_dur = None
                else:
                    st = str(row["delivery_status"])
                    delivered_at = dispatch_dt + timedelta(hours=act_hrs) if st == "Delivered" else None
                    actual_dur = act_hrs if st in ("Delivered", "Delayed") else None

                agent = agents[idx % 2]
                veh = vehicles[idx % len(vehicles)]
                cust = customer_user if idx % 3 == 0 else None

                shp = Shipment.objects.create(
                    tracking_id=f"LGS-2026-{10000 + idx}",
                    customer=cust,
                    origin_warehouse=orig_wh,
                    destination_warehouse=dest_wh,
                    origin_region=orig_reg,
                    destination_region=dest_reg,
                    origin_city=str(row["origin_city"]),
                    destination_city=str(row["destination_city"]),
                    origin_address=f"{orig_wh.name}, {row['origin_city']}",
                    destination_address=f"Sector {10 + (idx % 40)}, {row['destination_city']}",
                    recipient_name=f"Recipient {100 + idx}",
                    recipient_phone="+91-98111-22334",
                    origin_lat=float(row["origin_lat"]),
                    origin_lon=float(row["origin_lon"]),
                    destination_lat=float(row["destination_lat"]),
                    destination_lon=float(row["destination_lon"]),
                    weight_kg=float(row["weight_kg"]),
                    volume_cm3=float(row["volume_cm3"]),
                    priority=str(row["priority"]),
                    vehicle_type=str(row["vehicle_type"]),
                    assigned_agent=agent,
                    assigned_vehicle=veh,
                    route_distance_km=float(row["route_distance_km"]),
                    actual_route_km=float(row["actual_route_km"]),
                    expected_duration_hrs=exp_hrs,
                    actual_duration_hrs=actual_dur,
                    warehouse_processing_hrs=float(row["warehouse_processing_hrs"]),
                    weather_condition=str(row["weather_condition"]),
                    traffic_level=str(row["traffic_level"]),
                    previous_attempts=int(row["previous_attempts"]),
                    status=st,
                    is_delayed=bool(int(row["is_delayed"])),
                    dispatch_timestamp=dispatch_dt,
                    estimated_delivery_at=dispatch_dt + timedelta(hours=exp_hrs),
                    delivered_at=delivered_at,
                    is_sample_data=True,
                )

                ShipmentEvent.objects.create(
                    shipment=shp,
                    status="Shipment Created",
                    location_city=shp.origin_city,
                    notes="Sample benchmark shipment initialized.",
                    updated_by=sa_user,
                )
                if st != "Shipment Created":
                    ShipmentEvent.objects.create(
                        shipment=shp,
                        status=st,
                        location_city=shp.destination_city if st in ("Delivered", "Out for Delivery", "At Destination Hub") else shp.origin_city,
                        notes=f"Current operational stage: {st}",
                        updated_by=agent.user,
                    )

                if idx >= 105:
                    DeliveryRecord.objects.create(
                        shipment=shp,
                        agent=agent,
                        vehicle=veh,
                        scheduled_date=now.date(),
                        delivery_outcome="Delivered" if st == "Delivered" else "In Progress",
                        pod_verified=(st == "Delivered"),
                    )

                if st in ("Delayed", "Delivery Attempt Failed") and idx >= 100:
                    OperationalAlert.objects.create(
                        alert_type="ACTUAL_DELAY" if st == "Delayed" else "DELIVERY_FAILURE",
                        severity="HIGH" if st == "Delivery Attempt Failed" else "MEDIUM",
                        title=f"{st}: {shp.tracking_id}",
                        message=f"{shp.origin_city} -> {shp.destination_city} ({shp.weather_condition}, traffic: {shp.traffic_level})",
                        shipment=shp,
                        region=dest_reg,
                    )

        # Seed Delivery Routes
        route_defs = [
            ("RT-DEL-MUM-01", "Delhi NCR -> Mumbai Western Express", "Delhi NCR", "Mumbai", "North", "West", 28.6139, 77.2090, 19.0760, 72.8777, 1418.0, 1495.0, 29.5, "ACTIVE", 34.2, 91.5),
            ("RT-BLR-CHE-02", "Bengaluru -> Chennai Tech Corridor", "Bengaluru", "Chennai", "South", "South", 12.9716, 77.5946, 13.0827, 80.2707, 346.0, 358.0, 7.2, "ACTIVE", 14.0, 97.4),
            ("RT-KOL-PAT-03", "Kolkata -> Patna Eastern Trunk", "Kolkata", "Patna", "East", "East", 22.5726, 88.3639, 25.5941, 85.1376, 582.0, 648.0, 14.8, "DISRUPTED", 46.5, 83.2),
            ("RT-MUM-PUN-04", "Mumbai -> Pune Expressway Shuttle", "Mumbai", "Pune", "West", "West", 19.0760, 72.8777, 18.5204, 73.8567, 152.0, 159.0, 3.8, "COMPLETED", 18.5, 96.1),
        ]
        for rcode, rname, oc, dc, oreg, dreg, olat, olon, dlat, dlon, pkm, akm, ehrs, rst, dfreq, srate in route_defs:
            DeliveryRoute.objects.get_or_create(
                route_code=rcode,
                defaults={
                    "name": rname,
                    "origin_region": region_map[oreg],
                    "destination_region": region_map[dreg],
                    "origin_city": oc,
                    "destination_city": dc,
                    "origin_lat": olat,
                    "origin_lon": olon,
                    "destination_lat": dlat,
                    "destination_lon": dlon,
                    "planned_distance_km": pkm,
                    "actual_distance_km": akm,
                    "estimated_duration_hrs": ehrs,
                    "assigned_vehicle": vehicles[0],
                    "assigned_agent": agent1,
                    "status": rst,
                    "delay_frequency_pct": dfreq,
                    "success_rate_pct": srate,
                    "route_geometry": [[olat, olon], [dlat, dlon]],
                },
            )

        Notification.objects.get_or_create(
            user=demo_users["customer@logisense.io"],
            title="Welcome to LogiSense Intelligence",
            defaults={
                "message": "Track your shipments in real time and view ML-powered delivery ETAs.",
                "category": "SYSTEM",
            },
        )
        AuditLog.objects.create(
            actor=sa_user,
            actor_email=sa_user.email,
            actor_role="SUPER_ADMIN",
            action="CREATE",
            resource_type="SystemBootstrap",
            description="Initial LogiSense database bootstrap and sample benchmark data seeded.",
        )
