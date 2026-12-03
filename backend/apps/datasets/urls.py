import os
import re
import uuid
from pathlib import Path

import pandas as pd
from django.conf import settings
from django.db import transaction
from django.urls import include, path
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit.exceptions import log_audit
from apps.rbac.permissions import require_permissions
from data_science.preprocessing.pipeline import clean_logistics_dataset, validate_and_profile_dataset
from .models import Dataset, DatasetVersion

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def _safe_read_dataframe(file_path: Path) -> pd.DataFrame:
    ext = file_path.suffix.lower()
    if ext == ".csv":
        return pd.read_csv(file_path)
    if ext in (".xlsx", ".xls"):
        return pd.read_excel(file_path)
    raise ValueError("Unsupported file format.")


class DatasetVersionSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)

    class Meta:
        model = DatasetVersion
        fields = [
            "id",
            "version_number",
            "original_filename",
            "file_size_bytes",
            "row_count",
            "column_count",
            "quality_report",
            "cleaning_report",
            "is_cleaned",
            "created_by_name",
            "created_at",
        ]


class DatasetSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.full_name", read_only=True)
    versions = DatasetVersionSerializer(many=True, read_only=True)

    class Meta:
        model = Dataset
        fields = [
            "id",
            "name",
            "description",
            "source_type",
            "is_synthetic",
            "file_format",
            "current_version",
            "row_count",
            "column_count",
            "quality_score",
            "status",
            "uploaded_by_name",
            "versions",
            "created_at",
            "updated_at",
        ]


class DatasetViewSet(viewsets.ModelViewSet):
    serializer_class = DatasetSerializer
    queryset = Dataset.objects.select_related("uploaded_by").prefetch_related("versions__created_by").all()
    parser_classes = [MultiPartParser, FormParser]

    def get_permissions(self):
        if self.action in ("list", "retrieve", "preview", "explore"):
            return [IsAuthenticated(), require_permissions("datasets.view")()]
        return [IsAuthenticated(), require_permissions("datasets.manage")()]

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        uploaded_file = request.FILES.get("file")
        name = (request.data.get("name") or "").strip()
        description = request.data.get("description", "")
        is_synthetic = str(request.data.get("is_synthetic", "false")).lower() in ("1", "true", "yes")

        if not uploaded_file:
            return Response({"detail": "Please attach a CSV or Excel dataset file."}, status=status.HTTP_400_BAD_REQUEST)

        orig_name = Path(uploaded_file.name).name
        ext = Path(orig_name).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            return Response(
                {"detail": "Invalid file type. Only .csv, .xlsx, and .xls files are permitted."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if uploaded_file.size > 25 * 1024 * 1024:
            return Response({"detail": "Dataset file exceeds 25 MB upload limit."}, status=status.HTTP_400_BAD_REQUEST)

        storage_dir = Path(settings.DATASETS_STORAGE_DIR)
        storage_dir.mkdir(parents=True, exist_ok=True)
        safe_stem = re.sub(r"[^a-zA-Z0-9_-]", "_", Path(orig_name).stem)[:50]
        dest_path = storage_dir / f"{safe_stem}_{uuid.uuid4().hex[:8]}{ext}"

        with open(dest_path, "wb") as f:
            for chunk in uploaded_file.chunks():
                f.write(chunk)

        try:
            df = _safe_read_dataframe(dest_path)
            if df.empty:
                raise ValueError("Uploaded dataset contains 0 rows.")
        except Exception as exc:
            dest_path.unlink(missing_ok=True)
            return Response({"detail": f"Unable to parse dataset safely: {exc}"}, status=status.HTTP_400_BAD_REQUEST)

        quality = validate_and_profile_dataset(df)
        ds = Dataset.objects.create(
            name=name or orig_name,
            description=description,
            source_type="SYNTHETIC_BENCHMARK" if is_synthetic else "UPLOADED",
            is_synthetic=is_synthetic,
            file_format=ext.lstrip("."),
            current_version=1,
            row_count=quality["row_count"],
            column_count=quality["column_count"],
            quality_score=quality["quality_score"],
            status="VALIDATED" if quality["is_valid"] else "INVALID",
            uploaded_by=request.user,
        )
        DatasetVersion.objects.create(
            dataset=ds,
            version_number=1,
            file_path=str(dest_path),
            original_filename=orig_name,
            file_size_bytes=uploaded_file.size,
            row_count=quality["row_count"],
            column_count=quality["column_count"],
            quality_report=quality,
            created_by=request.user,
        )
        log_audit(
            request=request,
            action="DATASET_UPLOAD",
            resource_type="Dataset",
            resource_id=str(ds.id),
            description=f"Uploaded dataset '{ds.name}' ({quality['row_count']} rows, valid={quality['is_valid']})",
        )
        return Response(DatasetSerializer(ds).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def preview(self, request, pk=None):
        ds = self.get_object()
        ver = ds.versions.first()
        if not ver or not Path(ver.file_path).exists():
            return Response({"detail": "Dataset file not found on disk."}, status=status.HTTP_404_NOT_FOUND)
        df = _safe_read_dataframe(Path(ver.file_path))
        limit = min(100, int(request.query_params.get("limit", 25)))
        sample = df.head(limit).fillna("").to_dict(orient="records")
        return Response(
            {
                "dataset_id": ds.id,
                "name": ds.name,
                "version": ver.version_number,
                "columns": [str(c) for c in df.columns],
                "rows": sample,
                "quality_report": ver.quality_report,
                "cleaning_report": ver.cleaning_report,
            }
        )

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def preprocess(self, request, pk=None):
        ds = self.get_object()
        latest = ds.versions.first()
        if not latest or not Path(latest.file_path).exists():
            return Response({"detail": "Dataset file not found."}, status=status.HTTP_404_NOT_FOUND)
        df = _safe_read_dataframe(Path(latest.file_path))
        cleaned_df, cleaning_report = clean_logistics_dataset(df)
        quality = validate_and_profile_dataset(cleaned_df)

        new_ver_num = ds.current_version + 1
        clean_path = Path(settings.DATASETS_STORAGE_DIR) / f"dataset_{ds.id}_v{new_ver_num}_cleaned.csv"
        clean_path.parent.mkdir(parents=True, exist_ok=True)
        cleaned_df.to_csv(clean_path, index=False)

        DatasetVersion.objects.create(
            dataset=ds,
            version_number=new_ver_num,
            file_path=str(clean_path),
            original_filename=f"cleaned_v{new_ver_num}_{latest.original_filename}",
            file_size_bytes=clean_path.stat().st_size,
            row_count=len(cleaned_df),
            column_count=len(cleaned_df.columns),
            quality_report=quality,
            cleaning_report=cleaning_report,
            is_cleaned=True,
            created_by=request.user,
        )
        ds.current_version = new_ver_num
        ds.row_count = len(cleaned_df)
        ds.quality_score = quality["quality_score"]
        ds.status = "CLEANED" if quality["is_valid"] else "INVALID"
        ds.save()

        log_audit(request=request, action="UPDATE", resource_type="Dataset", resource_id=str(ds.id), description=f"Preprocessed dataset '{ds.name}' to v{new_ver_num}")
        return Response(DatasetSerializer(ds).data)

    @action(detail=True, methods=["get"])
    def explore(self, request, pk=None):
        ds = self.get_object()
        ver = ds.versions.first()
        if not ver or not Path(ver.file_path).exists():
            return Response({"detail": "Dataset file not found."}, status=status.HTTP_404_NOT_FOUND)
        df = _safe_read_dataframe(Path(ver.file_path))

        eda = {
            "row_count": len(df),
            "column_count": len(df.columns),
            "is_synthetic": ds.is_synthetic,
            "by_priority": [],
            "by_region": [],
            "by_weather": [],
            "duration_histogram": [],
        }
        if "priority" in df.columns:
            for p, grp in df.groupby("priority"):
                eda["by_priority"].append(
                    {
                        "priority": str(p),
                        "count": int(len(grp)),
                        "delay_rate_pct": round(float(grp["is_delayed"].mean() * 100), 2) if "is_delayed" in grp.columns else 0.0,
                        "avg_duration_hrs": round(float(grp["actual_duration_hrs"].mean()), 2) if "actual_duration_hrs" in grp.columns else 0.0,
                    }
                )
        if "destination_region" in df.columns:
            for reg, grp in df.groupby("destination_region"):
                eda["by_region"].append(
                    {
                        "region": str(reg),
                        "count": int(len(grp)),
                        "delay_rate_pct": round(float(grp["is_delayed"].mean() * 100), 2) if "is_delayed" in grp.columns else 0.0,
                        "avg_distance_km": round(float(grp["route_distance_km"].mean()), 2) if "route_distance_km" in grp.columns else 0.0,
                    }
                )
        if "weather_condition" in df.columns:
            for w, grp in df.groupby("weather_condition"):
                eda["by_weather"].append(
                    {
                        "weather": str(w),
                        "count": int(len(grp)),
                        "delay_rate_pct": round(float(grp["is_delayed"].mean() * 100), 2) if "is_delayed" in grp.columns else 0.0,
                    }
                )
        if "actual_duration_hrs" in df.columns:
            vals = pd.to_numeric(df["actual_duration_hrs"], errors="coerce").dropna()
            if len(vals) > 0:
                import numpy as np
                counts, edges = np.histogram(vals, bins=10)
                eda["duration_histogram"] = [
                    {"range": f"{round(edges[i], 1)}-{round(edges[i+1], 1)}h", "count": int(counts[i])}
                    for i in range(len(counts))
                ]
        return Response(eda)


router = DefaultRouter()
router.register("", DatasetViewSet, basename="dataset")
urlpatterns = [path("", include(router.urls))]
