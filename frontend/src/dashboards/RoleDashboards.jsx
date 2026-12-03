import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  Clock,
  Cpu,
  Database,
  MapPin,
  Package,
  RefreshCw,
  ShieldCheck,
  TrendingUp,
  Truck,
  Users,
  Warehouse as WarehouseIcon,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import LogisticsMap from "../components/LogisticsMap";
import { Card, ErrorBanner, KpiCard, LoadingState, PageHeader, RiskBadge, StatusBadge } from "../components/UI";
import { useAuth } from "../contexts/AuthContext";
import api, { extractApiError } from "../services/api";

const PIE_COLORS = ["#059669", "#2563eb", "#d97706", "#dc2626", "#6366f1", "#0ea5e9", "#64748b"];

function FilterToolbar({ filters, setFilters, regions, warehouses, hideOpsFilters = false }) {
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-3.5 mb-6 flex flex-wrap items-center gap-3">
      <select
        value={filters.status}
        onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))}
        className="px-3 py-1.5 text-xs font-medium bg-slate-50 border border-slate-200 rounded-lg"
      >
        <option value="">All Shipment Statuses</option>
        {["Shipment Created", "Pickup Scheduled", "Picked Up", "At Origin Hub", "In Transit", "At Destination Hub", "Out for Delivery", "Delivered", "Delayed", "Delivery Attempt Failed"].map((s) => (
          <option key={s} value={s}>{s}</option>
        ))}
      </select>

      {!hideOpsFilters && (
        <>
          <select
            value={filters.region}
            onChange={(e) => setFilters((f) => ({ ...f, region: e.target.value }))}
            className="px-3 py-1.5 text-xs font-medium bg-slate-50 border border-slate-200 rounded-lg"
          >
            <option value="">All Regions</option>
            {regions.map((r) => (
              <option key={r.id} value={r.id}>{r.name}</option>
            ))}
          </select>

          <select
            value={filters.warehouse}
            onChange={(e) => setFilters((f) => ({ ...f, warehouse: e.target.value }))}
            className="px-3 py-1.5 text-xs font-medium bg-slate-50 border border-slate-200 rounded-lg"
          >
            <option value="">All Warehouses</option>
            {warehouses.map((w) => (
              <option key={w.id} value={w.id}>{w.code} — {w.city}</option>
            ))}
          </select>
        </>
      )}

      <input
        type="date"
        value={filters.date_from}
        onChange={(e) => setFilters((f) => ({ ...f, date_from: e.target.value }))}
        className="px-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg"
      />
      <input
        type="date"
        value={filters.date_to}
        onChange={(e) => setFilters((f) => ({ ...f, date_to: e.target.value }))}
        className="px-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg"
      />
      <button
        onClick={() => setFilters({ status: "", region: "", warehouse: "", date_from: "", date_to: "" })}
        className="px-3 py-1.5 text-xs font-semibold text-slate-600 hover:text-slate-900"
      >
        Reset
      </button>
    </div>
  );
}

function SharedChartsGrid({ data }) {
  return (
    <div className="grid lg:grid-cols-3 gap-6 mb-6">
      <Card title="Shipment Volume & Delay Trend" subtitle="Chronological shipment throughput from database records" className="lg:col-span-2">
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data.shipment_trends || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Area type="monotone" dataKey="total" name="Total" stroke="#0f172a" fill="#cbd5e1" fillOpacity={0.4} />
              <Area type="monotone" dataKey="delivered" name="Delivered" stroke="#059669" fill="#10b981" fillOpacity={0.25} />
              <Area type="monotone" dataKey="delayed" name="Delayed" stroke="#dc2626" fill="#ef4444" fillOpacity={0.25} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <Card title="Status Distribution" subtitle="Live lifecycle breakdown">
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data.status_distribution || []}
                dataKey="count"
                nameKey="status"
                cx="50%"
                cy="50%"
                innerRadius={52}
                outerRadius={88}
                paddingAngle={2}
              >
                {(data.status_distribution || []).map((_, idx) => (
                  <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </Card>
    </div>
  );
}

export default function MasterDashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [extra, setExtra] = useState({});
  const [regions, setRegions] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [filters, setFilters] = useState({ status: "", region: "", warehouse: "", date_from: "", date_to: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const roleCode = user?.role_code || "CUSTOMER";

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = {};
      Object.entries(filters).forEach(([k, v]) => {
        if (v) params[k] = v;
      });
      const dashRes = await api.get("/analytics/dashboard/", { params });
      setData(dashRes.data);

      const extras = {};
      if (roleCode === "SUPER_ADMIN") {
        const [healthRes, alertsRes] = await Promise.all([
          api.get("/analytics/system-health/").catch(() => ({ data: null })),
          api.get("/notifications/alerts/?status=OPEN").catch(() => ({ data: { results: [] } })),
        ]);
        extras.health = healthRes.data;
        extras.alerts = alertsRes.data?.results || alertsRes.data || [];
      } else if (roleCode === "FLEET_MANAGER") {
        const [utilRes, routesRes] = await Promise.all([
          api.get("/fleet/vehicles/utilization/").catch(() => ({ data: null })),
          api.get("/routes/intelligence/").catch(() => ({ data: null })),
        ]);
        extras.fleetUtil = utilRes.data;
        extras.routeIntel = routesRes.data;
      } else if (roleCode === "DATA_ANALYST") {
        const [modelsRes, dsRes] = await Promise.all([
          api.get("/predictions/models/").catch(() => ({ data: { results: [] } })),
          api.get("/datasets/").catch(() => ({ data: { results: [] } })),
        ]);
        extras.models = modelsRes.data?.results || modelsRes.data || [];
        extras.datasets = dsRes.data?.results || dsRes.data || [];
      } else if (roleCode === "OPERATIONS_MANAGER") {
        const alertsRes = await api.get("/notifications/alerts/").catch(() => ({ data: { results: [] } }));
        extras.alerts = alertsRes.data?.results || alertsRes.data || [];
      }
      setExtra(extras);
    } catch (err) {
      setError(extractApiError(err, "Unable to load dashboard metrics."));
    } finally {
      setLoading(false);
    }
  }, [filters, roleCode]);

  useEffect(() => {
    if (roleCode !== "CUSTOMER" && roleCode !== "DELIVERY_AGENT") {
      api.get("/organizations/regions/").then((r) => setRegions(r.data || [])).catch(() => {});
      api.get("/warehouses/").then((r) => setWarehouses(r.data?.results || r.data || [])).catch(() => {});
    }
  }, [roleCode]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  if (loading && !data) return <LoadingState label="Aggregating live operational metrics..." />;
  if (error && !data) return <ErrorBanner message={error} onRetry={loadDashboard} />;

  const k = data?.kpis || {};
  const isRestrictedRole = roleCode === "CUSTOMER" || roleCode === "DELIVERY_AGENT";

  return (
    <div>
      <PageHeader
        title={`${user?.role_name || "Operations"} Command Center`}
        subtitle="Live database metrics, geospatial distribution, and predictive intelligence"
        badge={roleCode.replace("_", " ")}
        actions={
          <button
            onClick={loadDashboard}
            className="inline-flex items-center gap-2 px-3.5 py-2 bg-white border border-slate-200 rounded-lg text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Refresh
          </button>
        }
      />

      <FilterToolbar filters={filters} setFilters={setFilters} regions={regions} warehouses={warehouses} hideOpsFilters={isRestrictedRole} />

      {/* Primary KPI Row */}
      <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-5 gap-4 mb-6">
        <KpiCard title="Total Shipments" value={k.total_shipments} icon={Package} tone="slate" subtitle={`${k.pending_shipments} pending dispatch`} />
        <KpiCard title="Delivered" value={k.delivered_shipments} icon={CheckCircle2} tone="emerald" subtitle={`${k.on_time_delivery_pct}% on-time SLA`} />
        <KpiCard title="In Transit" value={k.in_transit_shipments} icon={Truck} tone="blue" subtitle={`Avg ${k.avg_delivery_distance_km} km`} />
        <KpiCard title="Delayed" value={k.delayed_shipments} icon={Clock} tone="amber" subtitle={`${k.failed_deliveries} failed attempts`} />
        <KpiCard
          title={isRestrictedRole ? "Avg Duration" : "Open Alerts"}
          value={isRestrictedRole ? `${k.avg_delivery_duration_hrs}h` : k.open_alerts_count}
          icon={isRestrictedRole ? TrendingUp : AlertTriangle}
          tone="red"
          subtitle={isRestrictedRole ? "Completed deliveries" : `${k.high_risk_zones_count} high-risk zones`}
        />
      </div>

      {/* Role-Specific Operational Highlight Panels */}
      {roleCode === "SUPER_ADMIN" && data?.platform_summary && (
        <div className="grid md:grid-cols-4 gap-4 mb-6">
          <KpiCard title="Active Users" value={`${data.platform_summary.active_users}/${data.platform_summary.total_users}`} icon={Users} tone="slate" />
          <KpiCard title="Active ML Models" value={data.platform_summary.active_ml_models} icon={Cpu} tone="blue" subtitle={`${data.platform_summary.total_predictions} predictions logged`} />
          <KpiCard title="Datasets" value={data.platform_summary.total_datasets} icon={Database} tone="emerald" />
          <KpiCard
            title="System Health"
            value={extra.health?.status || "HEALTHY"}
            icon={ShieldCheck}
            tone="emerald"
            subtitle={`DB: ${extra.health?.database?.engine || "connected"}`}
          />
        </div>
      )}

      {roleCode === "FLEET_MANAGER" && extra.fleetUtil && (
        <div className="grid md:grid-cols-3 gap-4 mb-6">
          <KpiCard title="Total Fleet Vehicles" value={extra.fleetUtil.total_vehicles} icon={Truck} tone="slate" />
          <KpiCard title="Fleet Utilization" value={`${extra.fleetUtil.fleet_utilization_pct}%`} icon={Activity} tone="blue" />
          <KpiCard title="Inefficient Corridors" value={extra.routeIntel?.inefficient_corridors_count ?? 0} icon={AlertTriangle} tone="amber" subtitle={`of ${extra.routeIntel?.total_corridors_analyzed ?? 0} corridors`} />
        </div>
      )}

      {roleCode === "DATA_ANALYST" && (
        <div className="grid md:grid-cols-2 gap-6 mb-6">
          <Card title="Deployed & Candidate ML Models" actions={<Link to="/data-science/evaluation" className="text-xs font-semibold text-red-600 hover:underline">Open Evaluation &rarr;</Link>}>
            <div className="space-y-2.5">
              {(extra.models || []).slice(0, 4).map((m) => (
                <div key={m.id} className="flex items-center justify-between p-3 rounded-lg bg-slate-50 border border-slate-200">
                  <div>
                    <div className="text-sm font-semibold text-slate-900">{m.name} ({m.algorithm})</div>
                    <div className="text-xs text-slate-500 font-mono">v{m.version} &bull; {m.task_type}</div>
                  </div>
                  <StatusBadge status={m.deployment_status} />
                </div>
              ))}
            </div>
          </Card>
          <Card title="Registered Logistics Datasets" actions={<Link to="/data-science/datasets" className="text-xs font-semibold text-red-600 hover:underline">Manage Datasets &rarr;</Link>}>
            <div className="space-y-2.5">
              {(extra.datasets || []).slice(0, 4).map((d) => (
                <div key={d.id} className="flex items-center justify-between p-3 rounded-lg bg-slate-50 border border-slate-200">
                  <div>
                    <div className="text-sm font-semibold text-slate-900">{d.name}</div>
                    <div className="text-xs text-slate-500">{d.row_count} rows &bull; Quality {d.quality_score}% {d.is_synthetic ? "(Synthetic Benchmark)" : ""}</div>
                  </div>
                  <StatusBadge status={d.status} />
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {/* Charts */}
      <SharedChartsGrid data={data} />

      {/* Regional Bar Chart + Live Geospatial Map */}
      <div className="grid lg:grid-cols-2 gap-6 mb-6">
        {!isRestrictedRole && (
          <Card title="Regional Delivery Performance" subtitle="On-time vs delay rate by destination region">
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.regional_performance || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="region" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="delivered" name="Delivered" fill="#059669" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="delayed" name="Delayed" fill="#d97706" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="failed" name="Failed" fill="#dc2626" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
        )}

        <Card
          title="Geospatial Shipment Distribution"
          subtitle="Interactive OpenStreetMap tracking of active & completed deliveries"
          className={isRestrictedRole ? "lg:col-span-2" : ""}
        >
          <LogisticsMap height="320px" shipments={data.map_shipments || []} />
        </Card>
      </div>

      {/* Warehouse Snapshot (Ops / Warehouse / Super Admin) */}
      {data?.warehouse_snapshot?.length > 0 && (
        <Card title="Warehouse Hub Capacity & Processing Bottlenecks" subtitle="Live occupancy & hub processing time monitoring">
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {data.warehouse_snapshot.map((wh) => (
              <div key={wh.id} className="p-4 rounded-xl border border-slate-200 bg-slate-50">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-mono font-bold text-slate-700">{wh.code}</span>
                  {wh.bottleneck ? <RiskBadge risk="High Risk" /> : <RiskBadge risk="Low Risk" />}
                </div>
                <div className="text-sm font-semibold text-slate-900 truncate">{wh.name}</div>
                <div className="text-xs text-slate-500 mt-1">{wh.city} &bull; Avg Proc: {wh.avg_processing_hrs}h</div>
                <div className="mt-3 w-full h-2 bg-slate-200 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full ${wh.utilization_pct > 85 ? "bg-red-600" : "bg-emerald-600"}`}
                    style={{ width: `${Math.min(100, wh.utilization_pct)}%` }}
                  />
                </div>
                <div className="text-[11px] font-mono text-slate-600 mt-1">{wh.utilization_pct}% capacity utilized</div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
