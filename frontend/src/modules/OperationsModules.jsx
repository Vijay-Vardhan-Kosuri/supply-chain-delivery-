import React, { useCallback, useEffect, useState } from "react";
import { Plus, Route as RouteIcon, Truck, Users, Warehouse as WarehouseIcon } from "lucide-react";
import LogisticsMap from "../components/LogisticsMap";
import { Card, EmptyState, ErrorBanner, KpiCard, LoadingState, Modal, PageHeader, RiskBadge, StatusBadge } from "../components/UI";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import api, { extractApiError } from "../services/api";

export function DeliveryOperationsPage() {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get("/deliveries/");
      setRecords(res.data?.results || res.data || []);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div>
      <PageHeader title="Delivery Operations & Schedules" subtitle="Active dispatch schedules, attempt tracking, and POD verification" />
      <ErrorBanner message={error} onRetry={load} />
      {loading ? (
        <LoadingState />
      ) : records.length === 0 ? (
        <EmptyState title="No delivery schedules found" />
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase text-slate-500">
                  <th className="py-3 px-4">Tracking ID</th>
                  <th className="py-3 px-4">Corridor</th>
                  <th className="py-3 px-4">Agent / Vehicle</th>
                  <th className="py-3 px-4">Scheduled Window</th>
                  <th className="py-3 px-4">Shipment Status</th>
                  <th className="py-3 px-4">POD Verified</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {records.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50">
                    <td className="py-3 px-4 font-mono text-xs font-semibold text-red-600">{r.tracking_id}</td>
                    <td className="py-3 px-4">{r.origin_city} &rarr; {r.destination_city}</td>
                    <td className="py-3 px-4 text-xs">{r.agent_name || "Unassigned"} ({r.vehicle_reg || "N/A"})</td>
                    <td className="py-3 px-4 font-mono text-xs">{r.scheduled_date} &bull; {r.scheduled_window}</td>
                    <td className="py-3 px-4"><StatusBadge status={r.shipment_status} /></td>
                    <td className="py-3 px-4 text-xs font-semibold">{r.pod_verified ? "Verified" : "Pending"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

export function RouteManagementPage() {
  const [routes, setRoutes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get("/routes/list/");
      const rows = res.data?.results || res.data || [];
      setRoutes(rows);
      if (rows.length) setSelected(rows[0]);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div>
      <PageHeader title="Route Management" subtitle="Configured linehaul and regional delivery corridors" />
      <ErrorBanner message={error} onRetry={load} />
      {loading ? (
        <LoadingState />
      ) : routes.length === 0 ? (
        <EmptyState title="No routes configured" />
      ) : (
        <div className="grid lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase text-slate-500">
                    <th className="py-3 px-4">Code</th>
                    <th className="py-3 px-4">Corridor</th>
                    <th className="py-3 px-4">Planned vs Actual</th>
                    <th className="py-3 px-4">Success / Delay</th>
                    <th className="py-3 px-4">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {routes.map((rt) => (
                    <tr
                      key={rt.id}
                      onClick={() => setSelected(rt)}
                      className={`cursor-pointer hover:bg-slate-50 ${selected?.id === rt.id ? "bg-red-50/40" : ""}`}
                    >
                      <td className="py-3 px-4 font-mono text-xs font-bold text-slate-900">{rt.route_code}</td>
                      <td className="py-3 px-4">
                        <div className="font-medium text-slate-900">{rt.name}</div>
                        <div className="text-xs text-slate-500">{rt.origin_city} &rarr; {rt.destination_city}</div>
                      </td>
                      <td className="py-3 px-4 font-mono text-xs">
                        {rt.planned_distance_km} km / {rt.actual_distance_km || "—"} km ({rt.detour_pct}%)
                      </td>
                      <td className="py-3 px-4 text-xs font-mono">
                        <span className="text-emerald-700">{rt.success_rate_pct}%</span> /{" "}
                        <span className="text-amber-700">{rt.delay_frequency_pct}% delay</span>
                      </td>
                      <td className="py-3 px-4"><StatusBadge status={rt.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <Card title={selected?.route_code || "Corridor Map"} subtitle={selected?.name || "Select a route"}>
            {selected && (
              <LogisticsMap
                height="340px"
                center={[(selected.origin_lat + selected.destination_lat) / 2, (selected.origin_lon + selected.destination_lon) / 2]}
                zoom={5}
                polylines={[
                  {
                    positions: [
                      [selected.origin_lat, selected.origin_lon],
                      [selected.destination_lat, selected.destination_lon],
                    ],
                    color: selected.status === "DISRUPTED" ? "#dc2626" : "#2563eb",
                    label: selected.name,
                  },
                ]}
              />
            )}
          </Card>
        </div>
      )}
    </div>
  );
}

export function FleetManagementPage() {
  const { hasPermission } = useAuth();
  const toast = useToast();
  const [vehicles, setVehicles] = useState([]);
  const [util, setUtil] = useState(null);
  const [regions, setRegions] = useState([]);
  const [orgs, setOrgs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [createOpen, setCreateOpen] = useState(false);
  const [form, setForm] = useState({ registration_number: "", vehicle_type: "Cargo Van", capacity_kg: 800, fuel_efficiency_km_per_l: 14, fuel_cost_per_liter: 96, region: "", organization: "" });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [vRes, uRes] = await Promise.all([api.get("/fleet/vehicles/"), api.get("/fleet/vehicles/utilization/")]);
      setVehicles(vRes.data?.results || vRes.data || []);
      setUtil(uRes.data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
    api.get("/organizations/regions/").then((r) => {
      setRegions(r.data || []);
      if (r.data?.length) setForm((f) => ({ ...f, region: r.data[0].id }));
    }).catch(() => {});
    api.get("/organizations/companies/").then((r) => {
      setOrgs(r.data || []);
      if (r.data?.length) setForm((f) => ({ ...f, organization: r.data[0].id }));
    }).catch(() => {});
  }, [load]);

  const createVehicle = async (e) => {
    e.preventDefault();
    try {
      await api.post("/fleet/vehicles/", form);
      toast.success("Vehicle added to fleet.");
      setCreateOpen(false);
      load();
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const toggleStatus = async (v, statusVal) => {
    try {
      await api.patch(`/fleet/vehicles/${v.id}/`, { status: statusVal });
      toast.success(`Updated ${v.registration_number} to ${statusVal}`);
      load();
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Fleet Management"
        subtitle="Vehicle capacity, availability status, fuel efficiency, and utilization"
        actions={
          hasPermission("fleet.manage") && (
            <button onClick={() => setCreateOpen(true)} className="inline-flex items-center gap-1.5 px-4 py-2 bg-red-600 hover:bg-red-700 text-white text-xs font-semibold rounded-lg">
              <Plus className="w-4 h-4" /> Register Vehicle
            </button>
          )
        }
      />
      {util && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <KpiCard title="Total Vehicles" value={util.total_vehicles} icon={Truck} />
          <KpiCard title="Fleet Utilization" value={`${util.fleet_utilization_pct}%`} tone="blue" />
          <KpiCard title="Available" value={util.status_breakdown?.AVAILABLE || 0} tone="emerald" />
          <KpiCard title="In Maintenance" value={util.status_breakdown?.MAINTENANCE || 0} tone="amber" />
        </div>
      )}
      {loading ? (
        <LoadingState />
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase text-slate-500">
                  <th className="py-3 px-4">Registration</th>
                  <th className="py-3 px-4">Type</th>
                  <th className="py-3 px-4">Region</th>
                  <th className="py-3 px-4">Capacity / Fuel</th>
                  <th className="py-3 px-4">Status</th>
                  {hasPermission("fleet.manage") && <th className="py-3 px-4 text-right">Update Status</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {vehicles.map((v) => (
                  <tr key={v.id} className="hover:bg-slate-50">
                    <td className="py-3 px-4 font-mono font-bold text-slate-900 text-xs">{v.registration_number}</td>
                    <td className="py-3 px-4">{v.vehicle_type}</td>
                    <td className="py-3 px-4 text-slate-600">{v.region_name}</td>
                    <td className="py-3 px-4 font-mono text-xs">{v.capacity_kg} kg &bull; {v.fuel_efficiency_km_per_l} km/L (&#8377;{v.estimated_cost_per_km}/km)</td>
                    <td className="py-3 px-4"><StatusBadge status={v.status} /></td>
                    {hasPermission("fleet.manage") && (
                      <td className="py-3 px-4 text-right">
                        <select
                          value={v.status}
                          onChange={(e) => toggleStatus(v, e.target.value)}
                          className="px-2 py-1 text-xs border border-slate-200 rounded-md bg-white"
                        >
                          {["AVAILABLE", "ON_ROUTE", "MAINTENANCE", "OUT_OF_SERVICE"].map((s) => (
                            <option key={s} value={s}>{s}</option>
                          ))}
                        </select>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Register Fleet Vehicle">
        <form onSubmit={createVehicle} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Registration Number</label>
              <input required value={form.registration_number} onChange={(e) => setForm({ ...form, registration_number: e.target.value })} placeholder="MH-12-LG-9001" className="w-full px-3 py-2 text-sm border rounded-lg" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Vehicle Type</label>
              <select value={form.vehicle_type} onChange={(e) => setForm({ ...form, vehicle_type: e.target.value })} className="w-full px-3 py-2 text-sm border rounded-lg">
                {["Two-Wheeler", "Cargo Van", "Light Truck", "Heavy Linehaul"].map((t) => <option key={t}>{t}</option>)}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Capacity (kg)</label>
              <input type="number" required value={form.capacity_kg} onChange={(e) => setForm({ ...form, capacity_kg: parseFloat(e.target.value) })} className="w-full px-3 py-2 text-sm border rounded-lg" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Km / Liter</label>
              <input type="number" step="0.1" required value={form.fuel_efficiency_km_per_l} onChange={(e) => setForm({ ...form, fuel_efficiency_km_per_l: parseFloat(e.target.value) })} className="w-full px-3 py-2 text-sm border rounded-lg" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Region</label>
              <select value={form.region} onChange={(e) => setForm({ ...form, region: e.target.value })} className="w-full px-3 py-2 text-sm border rounded-lg">
                {regions.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
              </select>
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="px-4 py-2 text-xs font-semibold border rounded-lg">Cancel</button>
            <button type="submit" className="px-4 py-2 text-xs font-semibold bg-red-600 text-white rounded-lg">Save Vehicle</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

export function WarehouseManagementPage() {
  const [warehouses, setWarehouses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/warehouses/")
      .then((res) => setWarehouses(res.data?.results || res.data || []))
      .catch((err) => setError(extractApiError(err)))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <PageHeader title="Warehouse & Hub Management" subtitle="Hub occupancy, inbound/outbound queues, and processing bottlenecks" />
      <ErrorBanner message={error} />
      {loading ? (
        <LoadingState />
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
          {warehouses.map((w) => {
            const bottleneck = w.utilization_pct > 85 || w.avg_processing_hrs > 3.0;
            return (
              <Card
                key={w.id}
                title={`${w.code} — ${w.city}`}
                subtitle={w.name}
                actions={<RiskBadge risk={bottleneck ? "High Risk" : "Low Risk"} />}
              >
                <div className="space-y-3 text-xs">
                  <div className="flex justify-between">
                    <span className="text-slate-500">Type / Region</span>
                    <span className="font-semibold">{w.warehouse_type} &bull; {w.region_name}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Avg Processing Time</span>
                    <span className="font-mono font-bold">{w.avg_processing_hrs} hrs</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Active Inbound / Outbound</span>
                    <span className="font-mono font-bold">{w.inbound_count} in / {w.outbound_count} out</span>
                  </div>
                  <div>
                    <div className="flex justify-between mb-1">
                      <span className="text-slate-500">Occupancy</span>
                      <span className="font-mono">{w.current_occupancy_units} / {w.capacity_units} ({w.utilization_pct}%)</span>
                    </div>
                    <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                      <div className={`h-full ${bottleneck ? "bg-red-600" : "bg-emerald-600"}`} style={{ width: `${Math.min(100, w.utilization_pct)}%` }} />
                    </div>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}

export function DeliveryAgentsPage() {
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/fleet/agents/")
      .then((res) => setAgents(res.data?.results || res.data || []))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <PageHeader title="Delivery Agents" subtitle="Field courier roster, vehicle assignment, and active delivery workload" />
      {loading ? (
        <LoadingState />
      ) : agents.length === 0 ? (
        <EmptyState title="No delivery agents available" />
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase text-slate-500">
                <th className="py-3 px-4">Agent Code</th>
                <th className="py-3 px-4">Name &amp; Contact</th>
                <th className="py-3 px-4">Region</th>
                <th className="py-3 px-4">Assigned Vehicle</th>
                <th className="py-3 px-4">Workload</th>
                <th className="py-3 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {agents.map((a) => (
                <tr key={a.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-mono text-xs font-bold">{a.agent_code}</td>
                  <td className="py-3 px-4">
                    <div className="font-semibold text-slate-900">{a.full_name}</div>
                    <div className="text-xs text-slate-500">{a.email}</div>
                  </td>
                  <td className="py-3 px-4">{a.region_name}</td>
                  <td className="py-3 px-4 font-mono text-xs">{a.vehicle_registration || "Unassigned"}</td>
                  <td className="py-3 px-4 font-mono text-xs">{a.active_deliveries} active / {a.completed_deliveries} delivered</td>
                  <td className="py-3 px-4"><StatusBadge status={a.availability_status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
