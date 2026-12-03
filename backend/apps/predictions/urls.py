from pathlib import Path
from django.conf import settings
from django.db import transaction
from django.urls import include, path
from rest_framework import generics, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter
from rest_framework.views import APIView

from apps.audit.exceptions import log_audit
from apps.datasets.models import Dataset
from apps.notifications.models import OperationalAlert
from apps.rbac.permissions import require_permissions, require_super_admin
from apps.shipments.models import Shipment
from data_science.classification.train_delay_model import train_delivery_delay_models
from data_science.regression.train_time_model import train_delivery_time_models
from .models import MLModel, ModelTrainingRun, PredictionRecord, SystemThresholdConfig
from .services import predict_delay_risk, predict_delivery_time


class MLModelSerializer(serializers.ModelSerializer):
    trained_by_name = serializers.CharField(source="trained_by.full_name", read_only=True)
    approved_by_name = serializers.CharField(source="approved_by.full_name", read_only=True)
    dataset_name = serializers.CharField(source="training_dataset.name", read_only=True)

    class Meta:
        model = MLModel
        fields = [
            "id",
            "name",
            "algorithm",
            "task_type",
            "version",
            "training_dataset",
            "dataset_name",
            "metrics",
            "feature_importance",
            "comparison_results",
            "evaluation_report",
            "deployment_status",
            "is_active",
            "trained_by_name",
            "approved_by_name",
            "created_at",
            "updated_at",
        ]


class ModelTrainingRunSerializer(serializers.ModelSerializer):
    triggered_by_name = serializers.CharField(source="triggered_by.full_name", read_only=True)
    dataset_name = serializers.CharField(source="dataset.name", read_only=True)

    class Meta:
        model = ModelTrainingRun
        fields = [
            "id",
            "ml_model",
            "dataset",
            "dataset_name",
            "task_type",
            "status",
            "train_rows",
            "test_rows",
            "best_algorithm",
            "metrics_summary",
            "error_message",
            "triggered_by_name",
            "created_at",
        ]


class PredictionRecordSerializer(serializers.ModelSerializer):
    tracking_id = serializers.CharField(source="shipment.tracking_id", read_only=True)
    model_name = serializers.CharField(source="ml_model.algorithm", read_only=True)
    requested_by_name = serializers.CharField(source="requested_by.full_name", read_only=True)

    class Meta:
        model = PredictionRecord
        fields = [
            "id",
            "prediction_type",
            "ml_model",
            "model_name",
            "shipment",
            "tracking_id",
            "input_payload",
            "predicted_duration_hrs",
            "uncertainty_lower_hrs",
            "uncertainty_upper_hrs",
            "estimated_delivery_at",
            "delay_probability",
            "predicted_status",
            "risk_category",
            "contributing_factors",
            "recommended_action",
            "requested_by_name",
            "created_at",
        ]


class MLModelViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MLModelSerializer
    queryset = MLModel.objects.select_related("training_dataset", "trained_by", "approved_by").all()
    filterset_fields = ["task_type", "deployment_status", "is_active"]

    def get_permissions(self):
        return [IsAuthenticated(), require_permissions("ml.view")()]

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def approve(self, request, pk=None):
        if not request.user.is_superuser and not require_super_admin()().has_permission(request, self):
            return Response({"detail": "Only Super Admin can approve ML models for production."}, status=status.HTTP_403_FORBIDDEN)
        model_obj = self.get_object()
        model_obj.deployment_status = "APPROVED"
        model_obj.approved_by = request.user
        model_obj.save(update_fields=["deployment_status", "approved_by"])
        log_audit(request=request, action="UPDATE", resource_type="MLModel", resource_id=str(model_obj.id), description=f"Approved ML model {model_obj.name} v{model_obj.version}")
        return Response(MLModelSerializer(model_obj).data)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def activate(self, request, pk=None):
        if not request.user.is_superuser and not require_super_admin()().has_permission(request, self):
            return Response({"detail": "Only Super Admin can deploy/activate ML models."}, status=status.HTTP_403_FORBIDDEN)
        model_obj = self.get_object()
        MLModel.objects.filter(task_type=model_obj.task_type, is_active=True).update(is_active=False, deployment_status="INACTIVE")
        model_obj.is_active = True
        model_obj.deployment_status = "ACTIVE"
        if not model_obj.approved_by:
            model_obj.approved_by = request.user
        model_obj.save()
        log_audit(request=request, action="MODEL_DEPLOY", resource_type="MLModel", resource_id=str(model_obj.id), description=f"Activated {model_obj.task_type} model {model_obj.algorithm} v{model_obj.version}")
        return Response(MLModelSerializer(model_obj).data)

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        if not request.user.is_superuser and not require_super_admin()().has_permission(request, self):
            return Response({"detail": "Only Super Admin can deactivate ML models."}, status=status.HTTP_403_FORBIDDEN)
        model_obj = self.get_object()
        model_obj.is_active = False
        model_obj.deployment_status = "INACTIVE"
        model_obj.save(update_fields=["is_active", "deployment_status"])
        return Response(MLModelSerializer(model_obj).data)


class TrainMLModelView(APIView):
    permission_classes = [IsAuthenticated, require_permissions("ml.train")]

    @transaction.atomic
    def post(self, request):
        task_type = (request.data.get("task_type") or "REGRESSION").upper()
        dataset_id = request.data.get("dataset_id")
        auto_activate = bool(request.data.get("auto_activate", False))

        dataset = Dataset.objects.filter(id=dataset_id).first() if dataset_id else Dataset.objects.first()
        if dataset and dataset.versions.exists():
            ds_path = dataset.versions.first().file_path
        else:
            ds_path = str(Path(settings.DATA_SCIENCE_DIR) / "datasets" / "synthetic_logistics_shipments.csv")

        if not Path(ds_path).exists():
            return Response({"detail": "Training dataset file not found."}, status=status.HTTP_400_BAD_REQUEST)

        models_dir = Path(settings.ML_MODELS_DIR)
        version_num = MLModel.objects.filter(task_type=task_type).count() + 1
        version_str = f"1.{version_num}.0"

        if task_type == "REGRESSION":
            report = train_delivery_time_models(ds_path, models_dir=models_dir)
            best_row = next((m for m in report["models_compared"] if m["model_name"] == report["best_model"]), report["models_compared"][0])
            metrics = {
                "mae_hrs": best_row["mae_hrs"],
                "rmse_hrs": best_row["rmse_hrs"],
                "r2_score": best_row["r2_score"],
                "residual_q10_hrs": report["uncertainty_calibration"]["residual_q10_hrs"],
                "residual_q90_hrs": report["uncertainty_calibration"]["residual_q90_hrs"],
            }
            name = "Delivery Time Predictor"
        elif task_type == "CLASSIFICATION":
            report = train_delivery_delay_models(ds_path, models_dir=models_dir)
            best_row = next((m for m in report["models_compared"] if m["model_name"] == report["best_model"]), report["models_compared"][0])
            metrics = {
                "accuracy": best_row["accuracy"],
                "precision": best_row["precision"],
                "recall": best_row["recall"],
                "f1_score": best_row["f1_score"],
                "roc_auc": best_row["roc_auc"],
                "calibrated_threshold": best_row["calibrated_threshold"],
                "confusion_matrix": best_row["confusion_matrix"],
            }
            name = "Delivery Delay Risk Classifier"
        else:
            return Response({"detail": "Unsupported task_type. Use REGRESSION or CLASSIFICATION."}, status=status.HTTP_400_BAD_REQUEST)

        # Only Super Admin can auto-activate immediately; otherwise enters EVALUATED stage awaiting approval
        can_deploy = request.user.is_superuser or (request.user.primary_role and request.user.primary_role.code == "SUPER_ADMIN")
        activate_now = auto_activate and can_deploy
        if activate_now:
            MLModel.objects.filter(task_type=task_type, is_active=True).update(is_active=False, deployment_status="INACTIVE")

        ml_obj = MLModel.objects.create(
            name=name,
            algorithm=report["best_model"],
            task_type=task_type,
            version=version_str,
            artifact_path=report["artifact_path"],
            training_dataset=dataset,
            metrics=metrics,
            feature_importance=best_row.get("feature_importance", []),
            comparison_results=report["models_compared"],
            evaluation_report=report,
            deployment_status="ACTIVE" if activate_now else "EVALUATED",
            is_active=activate_now,
            trained_by=request.user,
            approved_by=request.user if activate_now else None,
        )

        ModelTrainingRun.objects.create(
            ml_model=ml_obj,
            dataset=dataset,
            task_type=task_type,
            status="COMPLETED",
            train_rows=report["train_rows"],
            test_rows=report["test_rows"],
            best_algorithm=report["best_model"],
            metrics_summary=metrics,
            triggered_by=request.user,
        )
        log_audit(request=request, action="MODEL_TRAIN", resource_type="MLModel", resource_id=str(ml_obj.id), description=f"Trained {task_type} model {ml_obj.algorithm} v{version_str}")
        return Response(MLModelSerializer(ml_obj).data, status=status.HTTP_201_CREATED)


class PredictDeliveryTimeView(APIView):
    permission_classes = [IsAuthenticated, require_permissions("predictions.run")]

    def post(self, request):
        payload = dict(request.data)
        shipment = None
        if payload.get("shipment_id"):
            shipment = Shipment.objects.filter(id=payload["shipment_id"]).first()
            if shipment:
                payload.setdefault("origin_lat", shipment.origin_lat)
                payload.setdefault("origin_lon", shipment.origin_lon)
                payload.setdefault("destination_lat", shipment.destination_lat)
                payload.setdefault("destination_lon", shipment.destination_lon)
                payload.setdefault("route_distance_km", shipment.route_distance_km)
                payload.setdefault("weight_kg", shipment.weight_kg)
                payload.setdefault("priority", shipment.priority)
                payload.setdefault("vehicle_type", shipment.vehicle_type)
                payload.setdefault("origin_region", shipment.origin_region.name)
                payload.setdefault("destination_region", shipment.destination_region.name)
                payload.setdefault("weather_condition", shipment.weather_condition)
                payload.setdefault("traffic_level", shipment.traffic_level)
                payload.setdefault("warehouse_processing_hrs", shipment.warehouse_processing_hrs)
                payload.setdefault("previous_attempts", shipment.previous_attempts)
                payload.setdefault("expected_duration_hrs", shipment.expected_duration_hrs)

        result = predict_delivery_time(payload)
        rec = PredictionRecord.objects.create(
            prediction_type="DELIVERY_TIME",
            ml_model=result["ml_model"],
            shipment=shipment,
            input_payload=payload,
            predicted_duration_hrs=result["predicted_duration_hrs"],
            uncertainty_lower_hrs=result["uncertainty_lower_hrs"],
            uncertainty_upper_hrs=result["uncertainty_upper_hrs"],
            estimated_delivery_at=result["estimated_delivery_at"],
            requested_by=request.user,
        )
        return Response(
            {
                "prediction_id": rec.id,
                "model_name": result["model_name"],
                "model_version": result["model_version"],
                "predicted_duration_hrs": result["predicted_duration_hrs"],
                "uncertainty_lower_hrs": result["uncertainty_lower_hrs"],
                "uncertainty_upper_hrs": result["uncertainty_upper_hrs"],
                "uncertainty_note": result["uncertainty_note"],
                "estimated_delivery_at": result["estimated_delivery_at"].isoformat(),
                "computed_features": result["computed_features"],
            }
        )


class PredictDelayRiskView(APIView):
    permission_classes = [IsAuthenticated, require_permissions("predictions.run")]

    def post(self, request):
        payload = dict(request.data)
        shipment = None
        if payload.get("shipment_id"):
            shipment = Shipment.objects.filter(id=payload["shipment_id"]).first()
            if shipment:
                payload.setdefault("origin_lat", shipment.origin_lat)
                payload.setdefault("origin_lon", shipment.origin_lon)
                payload.setdefault("destination_lat", shipment.destination_lat)
                payload.setdefault("destination_lon", shipment.destination_lon)
                payload.setdefault("route_distance_km", shipment.route_distance_km)
                payload.setdefault("weight_kg", shipment.weight_kg)
                payload.setdefault("priority", shipment.priority)
                payload.setdefault("vehicle_type", shipment.vehicle_type)
                payload.setdefault("origin_region", shipment.origin_region.name)
                payload.setdefault("destination_region", shipment.destination_region.name)
                payload.setdefault("weather_condition", shipment.weather_condition)
                payload.setdefault("traffic_level", shipment.traffic_level)
                payload.setdefault("warehouse_processing_hrs", shipment.warehouse_processing_hrs)
                payload.setdefault("previous_attempts", shipment.previous_attempts)
                payload.setdefault("expected_duration_hrs", shipment.expected_duration_hrs)

        result = predict_delay_risk(payload)
        rec = PredictionRecord.objects.create(
            prediction_type="DELAY_RISK",
            ml_model=result["ml_model"],
            shipment=shipment,
            input_payload=payload,
            delay_probability=result["delay_probability"],
            predicted_status=result["predicted_status"],
            risk_category=result["risk_category"],
            contributing_factors=result["contributing_factors"],
            recommended_action=result["recommended_action"],
            requested_by=request.user,
        )

        cfg = SystemThresholdConfig.objects.filter(key="default").first()
        if result["risk_category"] == "High Risk" and (not cfg or cfg.auto_alert_on_high_risk):
            OperationalAlert.objects.create(
                alert_type="PREDICTED_DELAY",
                severity="HIGH",
                title=f"High Delay Risk Predicted ({result['delay_probability_pct']}%)",
                message=f"{'Shipment ' + shipment.tracking_id if shipment else 'Route scenario'}: {result['recommended_action']}",
                shipment=shipment,
                region=shipment.destination_region if shipment else None,
            )

        return Response(
            {
                "prediction_id": rec.id,
                "model_name": result["model_name"],
                "model_version": result["model_version"],
                "delay_probability": result["delay_probability"],
                "delay_probability_pct": result["delay_probability_pct"],
                "calibrated_threshold": result["calibrated_threshold"],
                "predicted_status": result["predicted_status"],
                "risk_category": result["risk_category"],
                "contributing_factors": result["contributing_factors"],
                "top_model_features": result["top_model_features"],
                "recommended_action": result["recommended_action"],
            }
        )


class PredictionHistoryListView(generics.ListAPIView):
    serializer_class = PredictionRecordSerializer
    permission_classes = [IsAuthenticated, require_permissions("ml.view")]
    queryset = PredictionRecord.objects.select_related("ml_model", "shipment", "requested_by").all()
    filterset_fields = ["prediction_type", "risk_category", "predicted_status"]


class TrainingRunsListView(generics.ListAPIView):
    serializer_class = ModelTrainingRunSerializer
    permission_classes = [IsAuthenticated, require_permissions("ml.view")]
    queryset = ModelTrainingRun.objects.select_related("ml_model", "dataset", "triggered_by").all()


class ThresholdConfigView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAuthenticated(), require_super_admin()()]

    def get(self, request):
        cfg, _ = SystemThresholdConfig.objects.get_or_create(key="default")
        return Response(
            {
                "low_risk_max_prob": cfg.low_risk_max_prob,
                "high_risk_min_prob": cfg.high_risk_min_prob,
                "warehouse_bottleneck_hrs": cfg.warehouse_bottleneck_hrs,
                "warehouse_high_util_pct": cfg.warehouse_high_util_pct,
                "auto_alert_on_high_risk": cfg.auto_alert_on_high_risk,
                "updated_at": cfg.updated_at,
            }
        )

    def patch(self, request):
        cfg, _ = SystemThresholdConfig.objects.get_or_create(key="default")
        for field in [
            "low_risk_max_prob",
            "high_risk_min_prob",
            "warehouse_bottleneck_hrs",
            "warehouse_high_util_pct",
            "auto_alert_on_high_risk",
        ]:
            if field in request.data:
                setattr(cfg, field, request.data[field])
        cfg.updated_by = request.user
        cfg.save()
        log_audit(request=request, action="UPDATE", resource_type="SystemThresholdConfig", resource_id="default", description="Updated global prediction & operational thresholds")
        return self.get(request)


router = DefaultRouter()
router.register("models", MLModelViewSet, basename="ml-model")

urlpatterns = [
    path("train/", TrainMLModelView.as_view(), name="ml-train"),
    path("predict-time/", PredictDeliveryTimeView.as_view(), name="predict-time"),
    path("predict-delay/", PredictDelayRiskView.as_view(), name="predict-delay"),
    path("history/", PredictionHistoryListView.as_view(), name="prediction-history"),
    path("training-runs/", TrainingRunsListView.as_view(), name="training-runs"),
    path("thresholds/", ThresholdConfigView.as_view(), name="system-thresholds"),
    path("", include(router.urls)),
]
