import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Cpu, Database, Play, Power, Sparkles, Upload } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, EmptyState, ErrorBanner, KpiCard, LoadingState, Modal, PageHeader, RiskBadge, StatusBadge } from "../components/UI";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import api, { extractApiError } from "../services/api";

export function DatasetManagementPage() {
  const { hasPermission } = useAuth();
  const toast = useToast();
  const [datasets, setDatasets] = useState([]);
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [file, setFile] = useState(null);
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [uploading, setUploading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get("/datasets/");
      setDatasets(res.data?.results || res.data || []);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("name", name || file.name);
      fd.append("description", desc);
      await api.post("/datasets/", fd, { headers: { "Content-Type": "multipart/form-data" } });
      toast.success("Dataset uploaded & validated.");
      setUploadOpen(false);
      setFile(null);
      setName("");
      load();
    } catch (err) {
      toast.error(extractApiError(err, "Upload failed."));
    } finally {
      setUploading(false);
    }
  };

  const inspectDataset = async (id) => {
    try {
      const res = await api.get(`/datasets/${id}/preview/`);
      setPreview(res.data);
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const preprocessDataset = async (id) => {
    try {
      await api.post(`/datasets/${id}/preprocess/`);
      toast.success("Dataset cleaned & new version saved.");
      load();
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Dataset Management"
        subtitle="Upload CSV/Excel logistics datasets, validate schemas, inspect outliers, and version cleaned data"
        actions={
          hasPermission("datasets.manage") && (
            <button onClick={() => setUploadOpen(true)} className="inline-flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white text-xs font-semibold rounded-lg">
              <Upload className="w-4 h-4" /> Upload Dataset
            </button>
          )
        }
      />

      {loading ? (
        <LoadingState />
      ) : datasets.length === 0 ? (
        <EmptyState title="No datasets registered" />
      ) : (
        <div className="space-y-4 mb-6">
          {datasets.map((d) => (
            <Card
              key={d.id}
              title={d.name}
              subtitle={`${d.description || "Logistics dataset"} • v${d.current_version} • ${d.row_count} rows × ${d.column_count} cols`}
              actions={
                <div className="flex items-center gap-2">
                  {d.is_synthetic && (
                    <span className="px-2 py-0.5 text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200 rounded-full">
                      Synthetic Benchmark
                    </span>
                  )}
                  <StatusBadge status={d.status} />
                  <button onClick={() => inspectDataset(d.id)} className="px-3 py-1.5 text-xs font-semibold border border-slate-200 rounded-lg hover:bg-slate-50">
                    Inspect Quality &amp; Preview
                  </button>
                  {hasPermission("datasets.manage") && (
                    <button onClick={() => preprocessDataset(d.id)} className="px-3 py-1.5 text-xs font-semibold bg-slate-900 text-white rounded-lg hover:bg-slate-800">
                      Run Cleaning
                    </button>
                  )}
                </div>
              }
            >
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div><span className="text-slate-500">Quality Score:</span> <span className="font-mono font-bold text-emerald-700">{d.quality_score}%</span></div>
                <div><span className="text-slate-500">Format:</span> <span className="uppercase font-mono">{d.file_format}</span></div>
                <div><span className="text-slate-500">Versions:</span> <span className="font-mono">{d.versions?.length || 1}</span></div>
                <div><span className="text-slate-500">Uploaded By:</span> <span>{d.uploaded_by_name || "System"}</span></div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {preview && (
        <Card title={`Preview & Quality Report: ${preview.name} (v${preview.version})`} subtitle={`Duplicates: ${preview.quality_report?.duplicate_rows ?? 0} | Quality: ${preview.quality_report?.quality_score ?? 0}%`}>
          {preview.quality_report?.errors?.length > 0 && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-xs text-red-800">
              Validation Errors: {preview.quality_report.errors.join("; ")}
            </div>
          )}
          <div className="overflow-x-auto max-h-80 border border-slate-200 rounded-lg">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="bg-slate-50 sticky top-0">
                <tr>
                  {preview.columns.slice(0, 10).map((col) => (
                    <th key={col} className="py-2 px-3 border-b font-semibold text-slate-600">{col}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono">
                {preview.rows.slice(0, 15).map((row, i) => (
                  <tr key={i}>
                    {preview.columns.slice(0, 10).map((col) => (
                      <td key={col} className="py-1.5 px-3 truncate max-w-[160px]">{String(row[col] ?? "")}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <Modal open={uploadOpen} onClose={() => setUploadOpen(false)} title="Upload Logistics Dataset (CSV / Excel)">
        <form onSubmit={handleUpload} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Dataset Name</label>
            <input required value={name} onChange={(e) => setName(e.target.value)} className="w-full px-3 py-2 text-sm border rounded-lg" placeholder="Q4 Regional Corridor Shipments" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Description</label>
            <textarea rows={2} value={desc} onChange={(e) => setDesc(e.target.value)} className="w-full px-3 py-2 text-sm border rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">CSV / Excel File (Max 25 MB)</label>
            <input type="file" accept=".csv,.xlsx,.xls" required onChange={(e) => setFile(e.target.files?.[0] || null)} className="w-full text-xs" />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setUploadOpen(false)} className="px-4 py-2 text-xs font-semibold border rounded-lg">Cancel</button>
            <button disabled={uploading} type="submit" className="px-4 py-2 text-xs font-semibold bg-red-600 text-white rounded-lg">
              {uploading ? "Validating..." : "Upload & Validate"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

export function DataExplorationPage() {
  const [datasets, setDatasets] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [eda, setEda] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/datasets/").then((res) => {
      const list = res.data?.results || res.data || [];
      setDatasets(list);
      if (list.length) setSelectedId(String(list[0].id));
    }).finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    api.get(`/datasets/${selectedId}/explore/`).then((res) => setEda(res.data)).catch(() => {});
  }, [selectedId]);

  if (loading) return <LoadingState />;

  return (
    <div>
      <PageHeader
        title="Exploratory Data Analysis (EDA)"
        subtitle="Statistical distributions, delay drivers by weather & priority, and regional breakdown"
        actions={
          <select value={selectedId} onChange={(e) => setSelectedId(e.target.value)} className="px-3 py-2 text-xs font-semibold bg-white border border-slate-200 rounded-lg">
            {datasets.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
          </select>
        }
      />

      {eda && (
        <div className="grid lg:grid-cols-2 gap-6">
          <Card title="Delay Rate by Destination Region (%)">
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={eda.by_region}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="region" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="delay_rate_pct" name="Delay Rate %" fill="#dc2626" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <Card title="Delay Rate by Weather Condition (%)">
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={eda.by_weather}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="weather" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="delay_rate_pct" name="Delay Rate %" fill="#d97706" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <Card title="Delivery Duration Distribution (Hours)">
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={eda.duration_histogram}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="range" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="count" name="Shipments" fill="#2563eb" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <Card title="Priority Tier Breakdown">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b text-slate-500 uppercase">
                    <th className="py-2">Priority</th>
                    <th className="py-2">Volume</th>
                    <th className="py-2">Avg Duration</th>
                    <th className="py-2">Delay Rate</th>
                  </tr>
                </thead>
                <tbody className="divide-y font-mono">
                  {eda.by_priority.map((p) => (
                    <tr key={p.priority}>
                      <td className="py-2 font-sans font-semibold">{p.priority}</td>
                      <td className="py-2">{p.count}</td>
                      <td className="py-2">{p.avg_duration_hrs}h</td>
                      <td className="py-2 text-red-700 font-bold">{p.delay_rate_pct}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}

export function ModelTrainingPage() {
  const { hasPermission } = useAuth();
  const toast = useToast();
  const [datasets, setDatasets] = useState([]);
  const [runs, setRuns] = useState([]);
  const [datasetId, setDatasetId] = useState("");
  const [taskType, setTaskType] = useState("REGRESSION");
  const [training, setTraining] = useState(false);

  const load = useCallback(async () => {
    const [dRes, rRes] = await Promise.all([api.get("/datasets/"), api.get("/predictions/training-runs/")]);
    const ds = dRes.data?.results || dRes.data || [];
    setDatasets(ds);
    if (ds.length && !datasetId) setDatasetId(String(ds[0].id));
    setRuns(rRes.data?.results || rRes.data || []);
  }, [datasetId]);

  useEffect(() => {
    load();
  }, [load]);

  const startTraining = async (e) => {
    e.preventDefault();
    setTraining(true);
    try {
      const res = await api.post("/predictions/train/", { task_type: taskType, dataset_id: datasetId || undefined });
      toast.success(`Trained ${res.data.algorithm} v${res.data.version} (${res.data.deployment_status}).`);
      load();
    } catch (err) {
      toast.error(extractApiError(err, "Training failed."));
    } finally {
      setTraining(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="ML Model Training Pipeline" subtitle="Leakage-free chronological training, cross-algorithm selection, and Joblib serialization" />

      {hasPermission("ml.train") && (
        <Card title="Trigger Training Experiment">
          <form onSubmit={startTraining} className="grid md:grid-cols-3 gap-4 items-end">
            <div>
              <label className="block text-xs font-semibold mb-1">Training Dataset</label>
              <select value={datasetId} onChange={(e) => setDatasetId(e.target.value)} className="w-full px-3 py-2 text-sm border rounded-lg">
                {datasets.map((d) => <option key={d.id} value={d.id}>{d.name} (v{d.current_version})</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Pipeline Task</label>
              <select value={taskType} onChange={(e) => setTaskType(e.target.value)} className="w-full px-3 py-2 text-sm border rounded-lg">
                <option value="REGRESSION">Delivery Time Prediction (Regression)</option>
                <option value="CLASSIFICATION">Delivery Delay Prediction (Classification)</option>
              </select>
            </div>
            <button disabled={training} type="submit" className="py-2.5 px-4 bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white text-xs font-semibold rounded-lg flex items-center justify-center gap-2">
              <Play className="w-4 h-4" /> {training ? "Training Models..." : "Train & Evaluate Pipeline"}
            </button>
          </form>
        </Card>
      )}

      <Card title="Training Run History">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b text-slate-500 uppercase">
                <th className="py-2.5 px-3">Run ID</th>
                <th className="py-2.5 px-3">Task</th>
                <th className="py-2.5 px-3">Best Algorithm</th>
                <th className="py-2.5 px-3">Train / Test Rows</th>
                <th className="py-2.5 px-3">Triggered By</th>
                <th className="py-2.5 px-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {runs.map((r) => (
                <tr key={r.id}>
                  <td className="py-2.5 px-3 font-mono">RUN-{r.id}</td>
                  <td className="py-2.5 px-3 font-semibold">{r.task_type}</td>
                  <td className="py-2.5 px-3 font-mono text-blue-700">{r.best_algorithm}</td>
                  <td className="py-2.5 px-3 font-mono">{r.train_rows} / {r.test_rows}</td>
                  <td className="py-2.5 px-3">{r.triggered_by_name}</td>
                  <td className="py-2.5 px-3"><StatusBadge status={r.status === "COMPLETED" ? "ACTIVE" : "EVALUATED"} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

export function ModelEvaluationPage() {
  const { user } = useAuth();
  const toast = useToast();
  const [models, setModels] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);

  const isSuperAdmin = user?.is_superuser || user?.role_code === "SUPER_ADMIN";

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get("/predictions/models/");
      const list = res.data?.results || res.data || [];
      setModels(list);
      if (list.length) setSelected((prev) => list.find((m) => m.id === prev?.id) || list[0]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const lifecycleAction = async (id, act) => {
    try {
      await api.post(`/predictions/models/${id}/${act}/`);
      toast.success(`Model ${act} completed.`);
      load();
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader title="Model Evaluation & Deployment Registry" subtitle="Controlled lifecycle: Training → Evaluation → Approval → Deployment" />

      <div className="grid lg:grid-cols-3 gap-6">
        <Card title="Registered ML Models" className="lg:col-span-1">
          <div className="space-y-2.5">
            {models.map((m) => (
              <div
                key={m.id}
                onClick={() => setSelected(m)}
                className={`p-3.5 rounded-xl border cursor-pointer transition-colors ${selected?.id === m.id ? "border-red-500 bg-red-50/40" : "border-slate-200 hover:bg-slate-50"}`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono font-bold text-slate-800">{m.algorithm}</span>
                  <StatusBadge status={m.deployment_status} />
                </div>
                <div className="text-xs text-slate-500 mt-1">{m.name} &bull; v{m.version}</div>
              </div>
            ))}
          </div>
        </Card>

        {selected && (
          <Card
            title={`${selected.name} — ${selected.algorithm} (v${selected.version})`}
            subtitle={`Task: ${selected.task_type} | Dataset: ${selected.dataset_name || "Benchmark"}`}
            className="lg:col-span-2"
            actions={
              isSuperAdmin && (
                <div className="flex gap-2">
                  {selected.deployment_status !== "ACTIVE" && (
                    <button onClick={() => lifecycleAction(selected.id, "activate")} className="px-3 py-1.5 text-xs font-semibold bg-emerald-600 text-white rounded-lg inline-flex items-center gap-1">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Activate
                    </button>
                  )}
                  {selected.is_active && (
                    <button onClick={() => lifecycleAction(selected.id, "deactivate")} className="px-3 py-1.5 text-xs font-semibold bg-slate-200 text-slate-800 rounded-lg inline-flex items-center gap-1">
                      <Power className="w-3.5 h-3.5" /> Deactivate
                    </button>
                  )}
                </div>
              )
            }
          >
            <div className="space-y-6">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {Object.entries(selected.metrics || {})
                  .filter(([, v]) => typeof v !== "object")
                  .map(([k, v]) => (
                    <div key={k} className="p-3 bg-slate-50 border border-slate-200 rounded-lg">
                      <div className="text-[11px] uppercase text-slate-500 font-semibold">{k.replace(/_/g, " ")}</div>
                      <div className="text-lg font-mono font-bold text-slate-900 mt-0.5">{String(v)}</div>
                    </div>
                  ))}
              </div>

              {selected.feature_importance?.length > 0 && (
                <div>
                  <h4 className="text-xs font-bold uppercase text-slate-500 mb-3">Top Feature Importances</h4>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={selected.feature_importance.slice(0, 10)} layout="vertical">
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis type="number" tick={{ fontSize: 11 }} />
                        <YAxis dataKey="feature" type="category" width={165} tick={{ fontSize: 10 }} />
                        <Tooltip />
                        <Bar dataKey="importance" fill="#dc2626" radius={[0, 4, 4, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}

export function PredictionHistoryPage() {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/predictions/history/").then((res) => setRecords(res.data?.results || res.data || [])).finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <PageHeader title="Prediction History" subtitle="Audit trail of all ML delivery time and delay risk inferences" />
      {loading ? (
        <LoadingState />
      ) : records.length === 0 ? (
        <EmptyState title="No predictions logged yet" subtitle="Run a delivery time or delay risk prediction to log inferences." />
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b text-slate-500 uppercase">
                <th className="py-3 px-4">Type</th>
                <th className="py-3 px-4">Model</th>
                <th className="py-3 px-4">Corridor / Input</th>
                <th className="py-3 px-4">Outcome</th>
                <th className="py-3 px-4">Requested By</th>
                <th className="py-3 px-4">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {records.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-semibold">{r.prediction_type}</td>
                  <td className="py-3 px-4 font-mono">{r.model_name || "Active"}</td>
                  <td className="py-3 px-4">{r.input_payload?.origin_city || "—"} &rarr; {r.input_payload?.destination_city || "—"}</td>
                  <td className="py-3 px-4">
                    {r.prediction_type === "DELIVERY_TIME" ? (
                      <span className="font-mono font-bold">{r.predicted_duration_hrs}h ({r.uncertainty_lower_hrs}-{r.uncertainty_upper_hrs}h)</span>
                    ) : (
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-bold">{Math.round((r.delay_probability || 0) * 100)}%</span>
                        <RiskBadge risk={r.risk_category} />
                      </div>
                    )}
                  </td>
                  <td className="py-3 px-4">{r.requested_by_name}</td>
                  <td className="py-3 px-4 font-mono text-slate-500">{new Date(r.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
