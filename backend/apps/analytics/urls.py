import csv
import io
import json
from pathlib import Path

import openpyxl
from django.conf import settings
from django.db import connection
from django.db.models import Avg, Count, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.urls import path
from django.utils import timezone
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.audit.exceptions import log_audit
from apps.datasets.models import Dataset
from apps.fleet.models import DeliveryAgent, Vehicle
from apps.notifications.models import OperationalAlert
from apps.predictions.models import MLModel, PredictionRecord
from apps.rbac.permissions import get_user_role_codes, require_permissions, require_super_admin
from apps.routes.models import DeliveryRoute
from apps.shipments.models import Shipment
from apps.warehouses.models import Warehouse


def _scoped_shipments(request):
    user = request.user
    qs = Shipment.objects.select_related("origin_region", "destination_region", "origin_warehouse", "assigned_agent__user", "assigned_vehicle")
    roles = get_user_role_codes(user)
    if user.is_superuser or "SUPER_ADMIN" in roles or "DATA_ANALYST" in roles or "FLEET_MANAGER" in roles:
        pass
    elif "OPERATIONS_MANAGER" in roles:
        if getattr(user, "assigned_region_id", None):
            qs = qs.filter(Q(origin_region_id=user.assigned_region_id) | Q(destination_region_id=user.assigned_region_id))
    elif "WAREHOUSE_MANAGER" in roles and getattr(user, "assigned_warehouse_id", None):
        qs = qs.filter(Q(origin_warehouse_id=user.assigned_warehouse_id) | Q(destination_warehouse_id=user.assigned_warehouse_id))
    elif "DELIVERY_AGENT" in roles:
        agent = getattr(user, "agent_profile", None)
        qs = qs.filter(assigned_agent=agent) if agent else qs.none()
    elif "CUSTOMER" in roles:
        qs = qs.filter(customer=user)
    else:
        qs = qs.none()

    # Optional query filters
    status_f = request.query_params.get("status")
    region_f = request.query_params.get("region")
    warehouse_f = request.query_params.get("warehouse")
    date_from = request.query_params.get("date_from")
    date_to = request.query_params.get("date_to")

    if status_f:
        qs = qs.filter(status=status_f)
    if region_f:
        qs = qs.filter(Q(origin_region_id=region_f) | Q(destination_region_id=region_f))
    if warehouse_f:
        qs = qs.filter(Q(origin_warehouse_id=warehouse_f) | Q(destination_warehouse_id=warehouse_f))
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)
    return qs


class MasterDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        roles = get_user_role_codes(user)
        qs = _scoped_shipments(request)

        total = qs.count()
        delivered = qs.filter(status="Delivered").count()
        in_transit = qs.filter(status__in=["Picked Up", "At Origin Hub", "In Transit", "At Destination Hub", "Out for Delivery"]).count()
        pending = qs.filter(status__in=["Shipment Created", "Pickup Scheduled"]).count()
        delayed = qs.filter(Q(status="Delayed") | Q(is_delayed=True)).count()
        failed = qs.filter(status__in=["Delivery Attempt Failed", "Returned to Origin"]).count()

        delivered_qs = qs.filter(status="Delivered")
        on_time_delivered = delivered_qs.filter(is_delayed=False).count()
        on_time_pct = round((on_time_delivered / delivered) * 100.0, 2) if delivered else 0.0

        agg = qs.aggregate(
            avg_duration=Avg("actual_duration_hrs"),
            avg_distance=Avg("route_distance_km"),
        )

        # Status distribution
        status_dist = [
            {"status": row["status"], "count": row["count"]}
            for row in qs.values("status").annotate(count=Count("id")).order_by("-count")
        ]

        # Daily trend (group by dispatch_timestamp date or created_at date)
        trend_qs = (
            qs.annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(
                total=Count("id"),
                delivered=Count("id", filter=Q(status="Delivered")),
                delayed=Count("id", filter=Q(is_delayed=True)),
            )
            .order_by("day")[:30]
        )
        shipment_trends = [
            {
                "date": row["day"].isoformat() if row["day"] else "",
                "total": row["total"],
                "delivered": row["delivered"],
                "delayed": row["delayed"],
            }
            for row in trend_qs
        ]

        # Regional performance (hidden for Customer & Delivery Agent)
        regional_perf = []
        if not roles.issubset({"CUSTOMER", "DELIVERY_AGENT"}):
            for row in (
                qs.values("destination_region__id", "destination_region__name")
                .annotate(
                    total=Count("id"),
                    delivered=Count("id", filter=Q(status="Delivered")),
                    delayed=Count("id", filter=Q(is_delayed=True)),
                    failed=Count("id", filter=Q(status__in=["Delivery Attempt Failed", "Returned to Origin"])),
                    avg_hrs=Avg("actual_duration_hrs"),
                )
                .order_by("-total")
            ):
                tot = row["total"] or 1
                regional_perf.append(
                    {
                        "region_id": row["destination_region__id"],
                        "region": row["destination_region__name"] or "Unassigned",
                        "total_shipments": row["total"],
                        "delivered": row["delivered"],
                        "delayed": row["delayed"],
                        "failed": row["failed"],
                        "on_time_pct": round(((row["delivered"] - row["delayed"]) / max(1, row["delivered"])) * 100.0, 2) if row["delivered"] else 0.0,
                        "delay_rate_pct": round((row["delayed"] / tot) * 100.0, 2),
                        "avg_duration_hrs": round(row["avg_hrs"] or 0.0, 2),
                    }
                )

        # Geographic map points (recent 80 shipments scoped to role)
        map_points = list(
            qs.values(
                "tracking_id",
                "origin_city",
                "destination_city",
                "origin_lat",
                "origin_lon",
                "destination_lat",
                "destination_lon",
                "status",
                "is_delayed",
                "priority",
            )[:80]
        )

        # Zone summary count
        zone_report_path = Path(settings.ML_MODELS_DIR) / "zone_risk_report.json"
        high_risk_zones_count = 0
        if zone_report_path.exists():
            zr = json.loads(zone_report_path.read_text())
            high_risk_zones_count = sum(1 for z in zr.get("zones", []) if z.get("risk_level") == "High Risk")

        payload = {
            "role": sorted(list(roles))[0] if roles else "CUSTOMER",
            "kpis": {
                "total_shipments": total,
                "delivered_shipments": delivered,
                "pending_shipments": pending,
                "in_transit_shipments": in_transit,
                "delayed_shipments": delayed,
                "failed_deliveries": failed,
                "on_time_delivery_pct": on_time_pct,
                "avg_delivery_duration_hrs": round(agg["avg_duration"] or 0.0, 2),
                "avg_delivery_distance_km": round(agg["avg_distance"] or 0.0, 2),
                "active_delivery_agents": DeliveryAgent.objects.exclude(availability_status="OFF_DUTY").count()
                if not roles.issubset({"CUSTOMER", "DELIVERY_AGENT"})
                else None,
                "active_vehicles": Vehicle.objects.filter(status__in=["AVAILABLE", "ON_ROUTE"]).count()
                if not roles.issubset({"CUSTOMER", "DELIVERY_AGENT"})
                else None,
                "high_risk_zones_count": high_risk_zones_count if not roles.issubset({"CUSTOMER", "DELIVERY_AGENT"}) else None,
                "open_alerts_count": OperationalAlert.objects.exclude(status="RESOLVED").count()
                if not roles.issubset({"CUSTOMER", "DELIVERY_AGENT"})
                else None,
            },
            "status_distribution": status_dist,
            "shipment_trends": shipment_trends,
            "regional_performance": regional_perf,
            "map_shipments": map_points,
        }

        if "SUPER_ADMIN" in roles or user.is_superuser:
            payload["platform_summary"] = {
                "total_users": User.objects.count(),
                "active_users": User.objects.filter(is_active=True).count(),
                "total_warehouses": Warehouse.objects.filter(is_active=True).count(),
                "total_datasets": Dataset.objects.count(),
                "active_ml_models": MLModel.objects.filter(is_active=True).count(),
                "total_predictions": PredictionRecord.objects.count(),
            }

        if "WAREHOUSE_MANAGER" in roles or "OPERATIONS_MANAGER" in roles or "SUPER_ADMIN" in roles:
            wh_qs = Warehouse.objects.all()
            if "WAREHOUSE_MANAGER" in roles and getattr(user, "assigned_warehouse_id", None):
                wh_qs = wh_qs.filter(id=user.assigned_warehouse_id)
            payload["warehouse_snapshot"] = [
                {
                    "id": w.id,
                    "code": w.code,
                    "name": w.name,
                    "city": w.city,
                    "utilization_pct": w.utilization_pct,
                    "avg_processing_hrs": w.avg_processing_hrs,
                    "bottleneck": w.utilization_pct > 85.0 or w.avg_processing_hrs > 3.0,
                }
                for w in wh_qs[:12]
            ]

        return Response(payload)


class HighRiskZonesView(APIView):
    permission_classes = [IsAuthenticated, require_permissions("intelligence.zones")]

    def get(self, request):
        report_path = Path(settings.ML_MODELS_DIR) / "zone_risk_report.json"
        if report_path.exists():
            data = json.loads(report_path.read_text())
        else:
            data = {"zones": [], "dbscan_hotspots": [], "kmeans_clusters": 0, "kmeans_silhouette_score": 0}
        return Response(data)


class PerformanceMonitoringView(APIView):
    permission_classes = [IsAuthenticated, require_permissions("analytics.view")]

    def get(self, request):
        # 1. Agent performance
        agents_perf = []
        for ag in DeliveryAgent.objects.select_related("user", "region", "assigned_vehicle").all()[:30]:
            ships = ag.assigned_shipments.all()
            tot = ships.count()
            delivered = ships.filter(status="Delivered").count()
            delayed = ships.filter(is_delayed=True).count()
            failed = ships.filter(status__in=["Delivery Attempt Failed", "Returned to Origin"]).count()
            avg_dur = ships.aggregate(avg=Avg("actual_duration_hrs"))["avg"] or 0.0
            on_time_rate = round(((delivered - delayed) / delivered) * 100.0, 2) if delivered else 0.0
            agents_perf.append(
                {
                    "agent_code": ag.agent_code,
                    "name": ag.user.full_name,
                    "region": ag.region.name,
                    "availability": ag.availability_status,
                    "total_shipments": tot,
                    "delivered": delivered,
                    "delayed": delayed,
                    "failed": failed,
                    "on_time_pct": max(0.0, on_time_rate),
                    "failure_rate_pct": round((failed / tot) * 100.0, 2) if tot else 0.0,
                    "avg_duration_hrs": round(avg_dur, 2),
                }
            )

        # 2. Vehicle performance
        vehicles_perf = []
        for veh in Vehicle.objects.select_related("region").all()[:30]:
            ships = veh.shipments.all()
            tot = ships.count()
            delayed = ships.filter(is_delayed=True).count()
            tot_km = sum(s.route_distance_km for s in ships)
            fuel_used_l = round(tot_km / max(1.0, veh.fuel_efficiency_km_per_l), 2)
            fuel_cost = round(fuel_used_l * veh.fuel_cost_per_liter, 2)
            vehicles_perf.append(
                {
                    "registration_number": veh.registration_number,
                    "vehicle_type": veh.vehicle_type,
                    "region": veh.region.name,
                    "status": veh.status,
                    "shipment_count": tot,
                    "delay_frequency_pct": round((delayed / tot) * 100.0, 2) if tot else 0.0,
                    "distance_covered_km": round(tot_km, 2),
                    "estimated_fuel_liters": fuel_used_l,
                    "estimated_transport_cost": fuel_cost,
                }
            )

        # 3. Warehouse performance
        warehouses_perf = []
        for wh in Warehouse.objects.select_related("region").all():
            out_qs = wh.origin_shipments.all()
            in_qs = wh.destination_shipments.all()
            tot_out = out_qs.count()
            del_out = out_qs.filter(is_delayed=True).count()
            warehouses_perf.append(
                {
                    "code": wh.code,
                    "name": wh.name,
                    "city": wh.city,
                    "region": wh.region.name,
                    "utilization_pct": wh.utilization_pct,
                    "avg_processing_hrs": wh.avg_processing_hrs,
                    "inbound_shipments": in_qs.count(),
                    "outbound_shipments": tot_out,
                    "outbound_delay_pct": round((del_out / tot_out) * 100.0, 2) if tot_out else 0.0,
                    "bottleneck": wh.utilization_pct > 85.0 or wh.avg_processing_hrs > 3.0,
                }
            )

        return Response(
            {
                "methodology": {
                    "on_time_pct": "(Delivered On-Time / Total Delivered) * 100",
                    "failure_rate_pct": "(Failed + Returned Shipments / Total Assigned Shipments) * 100",
                    "estimated_transport_cost": "(Total Route Distance km / Vehicle Fuel Efficiency km/L) * Fuel Cost per Liter",
                },
                "agents": agents_perf,
                "vehicles": vehicles_perf,
                "warehouses": warehouses_perf,
            }
        )


class ExportReportView(APIView):
    permission_classes = [IsAuthenticated, require_permissions("reports.export")]

    def get(self, request):
        fmt = (request.query_params.get("export_format") or "csv").lower()
        qs = _scoped_shipments(request)[:500]
        rows = [
            {
                "Tracking ID": s.tracking_id,
                "Origin City": s.origin_city,
                "Destination City": s.destination_city,
                "Region": s.destination_region.name,
                "Priority": s.priority,
                "Vehicle Type": s.vehicle_type,
                "Weight (kg)": s.weight_kg,
                "Distance (km)": s.route_distance_km,
                "Status": s.status,
                "Delayed": "Yes" if s.is_delayed else "No",
                "Expected (hrs)": s.expected_duration_hrs,
                "Actual (hrs)": s.actual_duration_hrs or "",
                "Created At": s.created_at.strftime("%Y-%m-%d %H:%M"),
            }
            for s in qs
        ]

        log_audit(request=request, action="EXPORT", resource_type="Report", description=f"Exported {len(rows)} shipment records as {fmt.upper()}")

        if fmt == "xlsx":
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "LogiSense Shipments"
            if rows:
                ws.append(list(rows[0].keys()))
                for r in rows:
                    ws.append(list(r.values()))
            buf = io.BytesIO()
            wb.save(buf)
            buf.seek(0)
            resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            resp["Content-Disposition"] = 'attachment; filename="logisense_shipments_report.xlsx"'
            return resp

        if fmt == "pdf":
            buf = io.BytesIO()
            p = canvas.Canvas(buf, pagesize=letter)
            p.setFont("Helvetica-Bold", 14)
            p.drawString(40, 750, "LogiSense Intelligence - Operational Shipment Report")
            p.setFont("Helvetica", 9)
            p.drawString(40, 734, f"Generated: {timezone.now().strftime('%Y-%m-%d %H:%M UTC')} | Records: {len(rows)}")
            y = 708
            p.setFont("Helvetica-Bold", 8)
            p.drawString(40, y, "Tracking ID | Route | Priority | Status | Dist(km) | Delayed")
            y -= 14
            p.setFont("Helvetica", 8)
            for r in rows[:45]:
                line = f"{r['Tracking ID']} | {r['Origin City']} -> {r['Destination City']} | {r['Priority']} | {r['Status']} | {r['Distance (km)']}km | {r['Delayed']}"
                p.drawString(40, y, line[:105])
                y -= 13
                if y < 50:
                    p.showPage()
                    y = 750
            p.save()
            buf.seek(0)
            resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
            resp["Content-Disposition"] = 'attachment; filename="logisense_shipments_report.pdf"'
            return resp

        # Default CSV
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="logisense_shipments_report.csv"'
        writer = csv.writer(resp)
        if rows:
            writer.writerow(list(rows[0].keys()))
            for r in rows:
                writer.writerow(list(r.values()))
        else:
            writer.writerow(["No records found for current filter"])
        return resp


class SystemHealthView(APIView):
    permission_classes = [IsAuthenticated, require_super_admin()]

    def get(self, request):
        db_ok = True
        db_vendor = connection.vendor
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception:
            db_ok = False

        models_dir = Path(settings.ML_MODELS_DIR)
        reg_exists = (models_dir / "delivery_time_regressor.joblib").exists()
        cls_exists = (models_dir / "delivery_delay_classifier.joblib").exists()
        zone_exists = (models_dir / "zone_clustering.joblib").exists()

        return Response(
            {
                "status": "HEALTHY" if db_ok else "DEGRADED",
                "database": {"connected": db_ok, "engine": db_vendor},
                "ml_artifacts": {
                    "delivery_time_regressor": reg_exists,
                    "delivery_delay_classifier": cls_exists,
                    "zone_clustering": zone_exists,
                },
                "counts": {
                    "users": User.objects.count(),
                    "shipments": Shipment.objects.count(),
                    "warehouses": Warehouse.objects.count(),
                    "vehicles": Vehicle.objects.count(),
                    "datasets": Dataset.objects.count(),
                    "ml_models": MLModel.objects.count(),
                    "predictions": PredictionRecord.objects.count(),
                    "open_alerts": OperationalAlert.objects.exclude(status="RESOLVED").count(),
                },
                "checked_at": timezone.now().isoformat(),
            }
        )


urlpatterns = [
    path("dashboard/", MasterDashboardView.as_view(), name="master-dashboard"),
    path("high-risk-zones/", HighRiskZonesView.as_view(), name="high-risk-zones"),
    path("performance/", PerformanceMonitoringView.as_view(), name="performance-monitoring"),
    path("export/", ExportReportView.as_view(), name="export-report"),
    path("system-health/", SystemHealthView.as_view(), name="system-health"),
]
