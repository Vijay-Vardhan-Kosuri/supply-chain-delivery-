import React, { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  CheckCircle2,
  Download,
  MapPin,
  MessageSquarePlus,
  Navigation,
  PackagePlus,
  Search,
  Truck,
  UserPlus,
} from "lucide-react";
import LogisticsMap from "../components/LogisticsMap";
import {
  Card,
  EmptyState,
  ErrorBanner,
  LoadingState,
  Modal,
  PageHeader,
  StatusBadge,
} from "../components/UI";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import api, { extractApiError } from "../services/api";

const ALL_STATUSES = [
  "Shipment Created",
  "Pickup Scheduled",
  "Picked Up",
  "At Origin Hub",
  "In Transit",
  "At Destination Hub",
  "Out for Delivery",
  "Delivered",
  "Delivery Attempt Failed",
  "Delayed",
  "Returned to Origin",
];

const CITY_PRESETS = [
  { city: "Delhi NCR", region: "North", lat: 28.6139, lon: 77.209 },
  { city: "Mumbai", region: "West", lat: 19.076, lon: 72.8777 },
  { city: "Bengaluru", region: "South", lat: 12.9716, lon: 77.5946 },
  { city: "Chennai", region: "South", lat: 13.0827, lon: 80.2707 },
  { city: "Hyderabad", region: "South", lat: 17.385, lon: 78.4867 },
  { city: "Kolkata", region: "East", lat: 22.5726, lon: 88.3639 },
  { city: "Pune", region: "West", lat: 18.5204, lon: 73.8567 },
  { city: "Patna", region: "East", lat: 25.5941, lon: 85.1376 },
];

export function ShipmentsPage() {
  const { hasPermission, user } = useAuth();
  const toast = useToast();
  const [shipments, setShipments] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [regions, setRegions] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [agents, setAgents] = useState([]);
  const [vehicles, setVehicles] = useState([]);

  const [createOpen, setCreateOpen] = useState(false);
  const [selectedShipment, setSelectedShipment] = useState(null);
  const [statusModal, setStatusModal] = useState(null);
  const [assignModal, setAssignModal] = useState(null);
  const [feedbackModal, setFeedbackModal] = useState(null);

  const [form, setForm] = useState({
    origin_city: "Delhi NCR",
    destination_city: "Mumbai",
    origin_region: "",
    destination_region: "",
    origin_warehouse: "",
    destination_warehouse: "",
    origin_lat: 28.6139,
    origin_lon: 77.209,
    destination_lat: 19.076,
    destination_lon: 72.8777,
    weight_kg: 18.5,
    priority: "Express",
    vehicle_type: "Light Truck",
    recipient_name: "",
    recipient_phone: "",
    destination_address: "",
    expected_duration_hrs: 28,
  });

  const [statusForm, setStatusForm] = useState({ status: "In Transit", location_city: "", notes: "", exception_reason: "", proof_of_delivery_note: "" });
  const [assignForm, setAssignForm] = useState({ agent_id: "", vehicle_id: "", notes: "" });
  const [fbForm, setFbForm] = useState({ feedback_type: "FEEDBACK", rating: 5, comment: "" });

  const loadShipments = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = { page };
      if (search) params.search = search;
      if (statusFilter) params.status = statusFilter;
      const res = await api.get("/shipments/", { params });
      setShipments(res.data?.results || res.data || []);
      setCount(res.data?.count || (res.data?.length ?? 0));
    } catch (err) {
      setError(extractApiError(err, "Failed to load shipments."));
    } finally {
      setLoading(false);
    }
  }, [page, search, statusFilter]);

  useEffect(() => {
    loadShipments();
  }, [loadShipments]);

  useEffect(() => {
    api.get("/organizations/regions/").then((r) => {
      const regs = r.data || [];
      setRegions(regs);
      if (regs.length) {
        setForm((f) => ({ ...f, origin_region: regs[0].id, destination_region: regs[1]?.id || regs[0].id }));
      }
    }).catch(() => {});
    if (hasPermission("warehouses.view")) api.get("/warehouses/").then((r) => setWarehouses(r.data?.results || r.data || [])).catch(() => {});
    if (hasPermission("agents.view")) api.get("/fleet/agents/").then((r) => setAgents(r.data?.results || r.data || [])).catch(() => {});
    if (hasPermission("fleet.view")) api.get("/fleet/vehicles/").then((r) => setVehicles(r.data?.results || r.data || [])).catch(() => {});
  }, [hasPermission]);

  const applyCityPreset = (field, cityName) => {
    const preset = CITY_PRESETS.find((c) => c.city === cityName);
    if (!preset) return;
    const regObj = regions.find((r) => r.name === preset.region);
    if (field === "origin") {
      setForm((f) => ({
        ...f,
        origin_city: preset.city,
        origin_lat: preset.lat,
        origin_lon: preset.lon,
        origin_region: regObj?.id || f.origin_region,
      }));
    } else {
      setForm((f) => ({
        ...f,
        destination_city: preset.city,
        destination_lat: preset.lat,
        destination_lon: preset.lon,
        destination_region: regObj?.id || f.destination_region,
      }));
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      const payload = { ...form };
      if (!payload.origin_warehouse) delete payload.origin_warehouse;
      if (!payload.destination_warehouse) delete payload.destination_warehouse;
      await api.post("/shipments/", payload);
      toast.success("Shipment created with unique tracking ID.");
      setCreateOpen(false);
      loadShipments();
    } catch (err) {
      toast.error(extractApiError(err, "Failed to create shipment."));
    }
  };

  const handleUpdateStatus = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/shipments/${statusModal.id}/update_status/`, statusForm);
      toast.success(`Shipment ${statusModal.tracking_id} updated to '${statusForm.status}'.`);
      setStatusModal(null);
      loadShipments();
    } catch (err) {
      toast.error(extractApiError(err, "Status update failed."));
    }
  };

  const handleAssign = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/shipments/${assignModal.id}/assign/`, assignForm);
      toast.success(`Assigned agent/vehicle to ${assignModal.tracking_id}.`);
      setAssignModal(null);
      loadShipments();
    } catch (err) {
      toast.error(extractApiError(err, "Assignment failed."));
    }
  };

  const handleFeedback = async (e) => {
    e.preventDefault();
    try {
      await api.post("/shipments/feedback/", { shipment: feedbackModal.id, ...fbForm });
      toast.success("Feedback submitted successfully.");
      setFeedbackModal(null);
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const handleExport = async (fmt) => {
    try {
      const res = await api.get(`/analytics/export/?export_format=${fmt}`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement("a");
      a.href = url;
      a.download = `logisense_shipments.${fmt}`;
      a.click();
      window.URL.revokeObjectURL(url);
      toast.success(`Exported ${fmt.toUpperCase()} report.`);
    } catch (err) {
      toast.error(extractApiError(err, "Export failed."));
    }
  };

  return (
    <div>
      <PageHeader
        title="Shipment Management"
        subtitle="End-to-end shipment orchestration, lifecycle tracking, and dispatch assignments"
        actions={
          <>
            {hasPermission("reports.export") && (
              <button
                onClick={() => handleExport("csv")}
                className="inline-flex items-center gap-1.5 px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                <Download className="w-3.5 h-3.5" /> CSV
              </button>
            )}
            {hasPermission("shipments.create") && (
              <button
                onClick={() => setCreateOpen(true)}
                className="inline-flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg text-xs font-semibold shadow-sm"
              >
                <PackagePlus className="w-4 h-4" /> New Shipment
              </button>
            )}
          </>
        }
      />

      {/* Search & Filter */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 mb-6 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setPage(1);
              setSearch(e.target.value);
            }}
            placeholder="Search by tracking ID, origin, destination..."
            className="w-full pl-9 pr-3 py-2 text-sm bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:border-red-500"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => {
            setPage(1);
            setStatusFilter(e.target.value);
          }}
          className="px-3 py-2 text-sm bg-slate-50 border border-slate-200 rounded-lg"
        >
          <option value="">All Statuses</option>
          {ALL_STATUSES.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
      </div>

      <ErrorBanner message={error} onRetry={loadShipments} />

      {loading ? (
        <LoadingState />
      ) : shipments.length === 0 ? (
        <EmptyState title="No shipments match your filter" subtitle="Create a new shipment or clear your search filter." />
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  <th className="py-3 px-4">Tracking ID</th>
                  <th className="py-3 px-4">Corridor</th>
                  <th className="py-3 px-4">Priority / Weight</th>
                  <th className="py-3 px-4">Distance</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Assignment</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {shipments.map((s) => (
                  <tr key={s.id} className="hover:bg-slate-50/70">
                    <td className="py-3 px-4">
                      <button
                        onClick={() => setSelectedShipment(s)}
                        className="font-mono font-semibold text-red-600 hover:underline text-xs"
                      >
                        {s.tracking_id}
                      </button>
                      {s.is_sample_data && (
                        <span className="ml-1.5 text-[10px] px-1.5 py-0.5 bg-slate-100 text-slate-500 rounded">SAMPLE</span>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      <div className="font-medium text-slate-900">{s.origin_city} &rarr; {s.destination_city}</div>
                      <div className="text-xs text-slate-500">{s.origin_region_name} to {s.destination_region_name}</div>
                    </td>
                    <td className="py-3 px-4">
                      <span className="font-medium text-slate-800">{s.priority}</span>
                      <div className="text-xs font-mono text-slate-500">{s.weight_kg} kg</div>
                    </td>
                    <td className="py-3 px-4 font-mono text-xs text-slate-700">{s.route_distance_km} km</td>
                    <td className="py-3 px-4">
                      <StatusBadge status={s.status} />
                    </td>
                    <td className="py-3 px-4 text-xs text-slate-600">
                      {s.assigned_agent_name ? (
                        <div>
                          <div className="font-medium text-slate-800">{s.assigned_agent_name}</div>
                          <div className="font-mono text-slate-500">{s.assigned_vehicle_reg}</div>
                        </div>
                      ) : (
                        <span className="text-slate-400">Unassigned</span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right space-x-1.5 whitespace-nowrap">
                      {hasPermission("shipments.update_status") && user?.role_code !== "CUSTOMER" && (
                        <button
                          onClick={() => {
                            setStatusForm({ status: s.status, location_city: s.destination_city, notes: "", exception_reason: "", proof_of_delivery_note: "" });
                            setStatusModal(s);
                          }}
                          className="px-2.5 py-1 text-xs font-semibold bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-md"
                        >
                          Update Status
                        </button>
                      )}
                      {hasPermission("shipments.assign") && (
                        <button
                          onClick={() => {
                            setAssignForm({ agent_id: s.assigned_agent || "", vehicle_id: s.assigned_vehicle || "", notes: "" });
                            setAssignModal(s);
                          }}
                          className="px-2.5 py-1 text-xs font-semibold bg-blue-50 hover:bg-blue-100 text-blue-700 rounded-md inline-flex items-center gap-1"
                        >
                          <UserPlus className="w-3 h-3" /> Assign
                        </button>
                      )}
                      {user?.role_code === "CUSTOMER" && (
                        <button
                          onClick={() => setFeedbackModal(s)}
                          className="px-2.5 py-1 text-xs font-semibold bg-amber-50 hover:bg-amber-100 text-amber-800 rounded-md inline-flex items-center gap-1"
                        >
                          <MessageSquarePlus className="w-3 h-3" /> Feedback
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="px-4 py-3 border-t border-slate-200 flex items-center justify-between text-xs text-slate-600">
            <span>Showing {shipments.length} of {count} shipments</span>
            <div className="flex gap-2">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="px-3 py-1 rounded border border-slate-200 disabled:opacity-40 hover:bg-slate-50"
              >
                Previous
              </button>
              <span className="px-2 py-1 font-mono">Page {page}</span>
              <button
                disabled={shipments.length < 20}
                onClick={() => setPage((p) => p + 1)}
                className="px-3 py-1 rounded border border-slate-200 disabled:opacity-40 hover:bg-slate-50"
              >
                Next
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create Shipment Modal */}
      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Create New Shipment" maxWidth="max-w-2xl">
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Origin City</label>
              <select
                value={form.origin_city}
                onChange={(e) => applyCityPreset("origin", e.target.value)}
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
              >
                {CITY_PRESETS.map((c) => <option key={c.city} value={c.city}>{c.city}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Destination City</label>
              <select
                value={form.destination_city}
                onChange={(e) => applyCityPreset("dest", e.target.value)}
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
              >
                {CITY_PRESETS.map((c) => <option key={c.city} value={c.city}>{c.city}</option>)}
              </select>
            </div>
          </div>

          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Weight (kg)</label>
              <input
                type="number"
                step="0.1"
                min="0.1"
                required
                value={form.weight_kg}
                onChange={(e) => setForm({ ...form, weight_kg: parseFloat(e.target.value) })}
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Priority</label>
              <select
                value={form.priority}
                onChange={(e) => setForm({ ...form, priority: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
              >
                {["Standard", "Express", "Same-Day", "Economy"].map((p) => <option key={p}>{p}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Vehicle Type</label>
              <select
                value={form.vehicle_type}
                onChange={(e) => setForm({ ...form, vehicle_type: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
              >
                {["Two-Wheeler", "Cargo Van", "Light Truck", "Heavy Linehaul"].map((v) => <option key={v}>{v}</option>)}
              </select>
            </div>
          </div>

          {warehouses.length > 0 && (
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Origin Warehouse</label>
                <select
                  value={form.origin_warehouse}
                  onChange={(e) => setForm({ ...form, origin_warehouse: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                >
                  <option value="">Auto / None</option>
                  {warehouses.map((w) => <option key={w.id} value={w.id}>{w.code} — {w.city}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Destination Warehouse</label>
                <select
                  value={form.destination_warehouse}
                  onChange={(e) => setForm({ ...form, destination_warehouse: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                >
                  <option value="">Auto / None</option>
                  {warehouses.map((w) => <option key={w.id} value={w.id}>{w.code} — {w.city}</option>)}
                </select>
              </div>
            </div>
          )}

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Recipient Name</label>
              <input
                value={form.recipient_name}
                onChange={(e) => setForm({ ...form, recipient_name: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                placeholder="Recipient full name"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Recipient Phone</label>
              <input
                value={form.recipient_phone}
                onChange={(e) => setForm({ ...form, recipient_phone: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                placeholder="+91-98..."
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Destination Address</label>
            <input
              value={form.destination_address}
              onChange={(e) => setForm({ ...form, destination_address: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
              placeholder="Street, industrial hub, pin code"
            />
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="px-4 py-2 text-xs font-semibold border border-slate-300 rounded-lg">
              Cancel
            </button>
            <button type="submit" className="px-5 py-2 text-xs font-semibold bg-red-600 hover:bg-red-700 text-white rounded-lg">
              Create Shipment
            </button>
          </div>
        </form>
      </Modal>

      {/* Shipment Detail & Timeline Modal */}
      <Modal open={Boolean(selectedShipment)} onClose={() => setSelectedShipment(null)} title={`Shipment ${selectedShipment?.tracking_id || ""}`} maxWidth="max-w-2xl">
        {selectedShipment && (
          <div className="space-y-5">
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs bg-slate-50 p-4 rounded-xl border border-slate-200">
              <div><span className="text-slate-500">Origin:</span> <span className="font-semibold">{selectedShipment.origin_city}</span></div>
              <div><span className="text-slate-500">Destination:</span> <span className="font-semibold">{selectedShipment.destination_city}</span></div>
              <div><span className="text-slate-500">Status:</span> <StatusBadge status={selectedShipment.status} /></div>
              <div><span className="text-slate-500">Distance:</span> <span className="font-mono">{selectedShipment.route_distance_km} km</span></div>
              <div><span className="text-slate-500">Weight:</span> <span className="font-mono">{selectedShipment.weight_kg} kg</span></div>
              <div><span className="text-slate-500">Priority:</span> <span className="font-semibold">{selectedShipment.priority}</span></div>
            </div>

            <LogisticsMap
              height="220px"
              center={[selectedShipment.destination_lat, selectedShipment.destination_lon]}
              zoom={5}
              shipments={[selectedShipment]}
              polylines={[
                {
                  positions: [
                    [selectedShipment.origin_lat, selectedShipment.origin_lon],
                    [selectedShipment.destination_lat, selectedShipment.destination_lon],
                  ],
                  color: "#dc2626",
                },
              ]}
            />

            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3">Event Timeline</h4>
              <div className="space-y-3 border-l-2 border-slate-200 pl-4">
                {(selectedShipment.events || []).map((ev) => (
                  <div key={ev.id} className="relative">
                    <div className="w-2.5 h-2.5 rounded-full bg-red-600 absolute -left-[21px] top-1" />
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-bold text-slate-900">{ev.status}</span>
                      <span className="font-mono text-slate-400">{new Date(ev.timestamp).toLocaleString()}</span>
                    </div>
                    <p className="text-xs text-slate-600 mt-0.5">{ev.location_city} &mdash; {ev.notes}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </Modal>

      {/* Update Status Modal */}
      <Modal open={Boolean(statusModal)} onClose={() => setStatusModal(null)} title={`Update Status: ${statusModal?.tracking_id || ""}`}>
        <form onSubmit={handleUpdateStatus} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">New Status</label>
            <select
              value={statusForm.status}
              onChange={(e) => setStatusForm({ ...statusForm, status: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            >
              {(user?.role_code === "DELIVERY_AGENT"
                ? ["Picked Up", "Out for Delivery", "Delivered", "Delivery Attempt Failed", "Delayed"]
                : user?.role_code === "WAREHOUSE_MANAGER"
                ? ["Pickup Scheduled", "At Origin Hub", "In Transit", "At Destination Hub", "Delayed"]
                : ALL_STATUSES
              ).map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Current Hub / City</label>
            <input
              value={statusForm.location_city}
              onChange={(e) => setStatusForm({ ...statusForm, location_city: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Operational Notes / Proof of Delivery</label>
            <textarea
              rows={3}
              value={statusForm.notes}
              onChange={(e) => setStatusForm({ ...statusForm, notes: e.target.value, proof_of_delivery_note: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
              placeholder="Hub scan remarks, POD recipient signature ref, or delay reason..."
            />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setStatusModal(null)} className="px-4 py-2 text-xs font-semibold border rounded-lg">Cancel</button>
            <button type="submit" className="px-4 py-2 text-xs font-semibold bg-red-600 text-white rounded-lg">Save Status</button>
          </div>
        </form>
      </Modal>

      {/* Assign Modal */}
      <Modal open={Boolean(assignModal)} onClose={() => setAssignModal(null)} title={`Assign Resources: ${assignModal?.tracking_id || ""}`}>
        <form onSubmit={handleAssign} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Delivery Agent</label>
            <select
              value={assignForm.agent_id}
              onChange={(e) => setAssignForm({ ...assignForm, agent_id: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            >
              <option value="">Select Delivery Agent</option>
              {agents.map((a) => (
                <option key={a.id} value={a.id}>{a.agent_code} — {a.full_name} ({a.availability_status})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Vehicle</label>
            <select
              value={assignForm.vehicle_id}
              onChange={(e) => setAssignForm({ ...assignForm, vehicle_id: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            >
              <option value="">Select Vehicle</option>
              {vehicles.map((v) => (
                <option key={v.id} value={v.id}>{v.registration_number} ({v.vehicle_type} - {v.status})</option>
              ))}
            </select>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setAssignModal(null)} className="px-4 py-2 text-xs font-semibold border rounded-lg">Cancel</button>
            <button type="submit" className="px-4 py-2 text-xs font-semibold bg-slate-900 text-white rounded-lg">Confirm Assignment</button>
          </div>
        </form>
      </Modal>

      {/* Customer Feedback Modal */}
      <Modal open={Boolean(feedbackModal)} onClose={() => setFeedbackModal(null)} title={`Feedback / Complaint: ${feedbackModal?.tracking_id || ""}`}>
        <form onSubmit={handleFeedback} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Type</label>
              <select value={fbForm.feedback_type} onChange={(e) => setFbForm({ ...fbForm, feedback_type: e.target.value })} className="w-full px-3 py-2 text-sm border rounded-lg">
                <option value="FEEDBACK">Delivery Feedback</option>
                <option value="COMPLAINT">Raise Complaint</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Rating (1-5)</label>
              <input type="number" min={1} max={5} value={fbForm.rating} onChange={(e) => setFbForm({ ...fbForm, rating: parseInt(e.target.value, 10) })} className="w-full px-3 py-2 text-sm border rounded-lg" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Details</label>
            <textarea required rows={3} value={fbForm.comment} onChange={(e) => setFbForm({ ...fbForm, comment: e.target.value })} className="w-full px-3 py-2 text-sm border rounded-lg" />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setFeedbackModal(null)} className="px-4 py-2 text-xs font-semibold border rounded-lg">Cancel</button>
            <button type="submit" className="px-4 py-2 text-xs font-semibold bg-red-600 text-white rounded-lg">Submit</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

export function ShipmentTrackingPage() {
  const [searchParams] = useSearchParams();
  const [trackingId, setTrackingId] = useState(searchParams.get("id") || "");
  const [shipment, setShipment] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const lookup = useCallback(async (idVal) => {
    const clean = (idVal || "").trim();
    if (!clean) return;
    setLoading(true);
    setError("");
    try {
      const res = await api.get(`/shipments/track/${encodeURIComponent(clean)}/`);
      setShipment(res.data);
    } catch (err) {
      setShipment(null);
      setError(extractApiError(err, "Tracking ID not found or outside your access scope."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const q = searchParams.get("id");
    if (q) {
      setTrackingId(q);
      lookup(q);
    } else {
      // Load most recent accessible shipment as initial preview
      api.get("/shipments/").then((res) => {
        const first = (res.data?.results || res.data || [])[0];
        if (first) {
          setTrackingId(first.tracking_id);
          setShipment(first);
        }
      }).catch(() => {});
    }
  }, [searchParams, lookup]);

  return (
    <div>
      <PageHeader title="Shipment Tracking" subtitle="Real-time milestone timeline and corridor map inspection" />
      <form
        onSubmit={(e) => {
          e.preventDefault();
          lookup(trackingId);
        }}
        className="bg-white border border-slate-200 rounded-xl p-4 mb-6 flex gap-3"
      >
        <div className="relative flex-1">
          <Navigation className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={trackingId}
            onChange={(e) => setTrackingId(e.target.value)}
            placeholder="Enter Tracking ID (e.g. LGS-2026-10110)..."
            className="w-full pl-9 pr-4 py-2.5 text-sm font-mono bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:border-red-600"
          />
        </div>
        <button type="submit" className="px-5 py-2.5 bg-red-600 hover:bg-red-700 text-white text-sm font-semibold rounded-lg">
          Track
        </button>
      </form>

      <ErrorBanner message={error} />
      {loading ? (
        <LoadingState label="Retrieving shipment telemetry..." />
      ) : shipment ? (
        <div className="grid lg:grid-cols-3 gap-6">
          <Card title={shipment.tracking_id} subtitle={`${shipment.origin_city} -> ${shipment.destination_city}`} className="lg:col-span-2">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-5 p-4 bg-slate-50 rounded-xl border border-slate-200 text-xs">
              <div><div className="text-slate-500">Current Status</div><div className="mt-1"><StatusBadge status={shipment.status} /></div></div>
              <div><div className="text-slate-500">Priority</div><div className="font-bold mt-1">{shipment.priority}</div></div>
              <div><div className="text-slate-500">Corridor Distance</div><div className="font-mono font-bold mt-1">{shipment.route_distance_km} km</div></div>
              <div><div className="text-slate-500">Estimated Delivery</div><div className="font-mono font-bold mt-1">{shipment.estimated_delivery_at ? new Date(shipment.estimated_delivery_at).toLocaleDateString() : "Pending"}</div></div>
            </div>
            <LogisticsMap
              height="340px"
              center={[(shipment.origin_lat + shipment.destination_lat) / 2, (shipment.origin_lon + shipment.destination_lon) / 2]}
              zoom={5}
              shipments={[shipment]}
              polylines={[
                {
                  positions: [
                    [shipment.origin_lat, shipment.origin_lon],
                    [shipment.destination_lat, shipment.destination_lon],
                  ],
                  color: shipment.is_delayed ? "#d97706" : "#dc2626",
                },
              ]}
            />
          </Card>

          <Card title="Audit Milestone History" subtitle="Timestamped scan & custody events">
            <div className="space-y-4 border-l-2 border-slate-200 pl-4">
              {(shipment.events || []).map((ev) => (
                <div key={ev.id} className="relative">
                  <div className="w-3 h-3 rounded-full bg-red-600 border-2 border-white shadow absolute -left-[23px] top-1" />
                  <div className="text-xs font-bold text-slate-900">{ev.status}</div>
                  <div className="text-[11px] font-mono text-slate-400">{new Date(ev.timestamp).toLocaleString()}</div>
                  <p className="text-xs text-slate-600 mt-1">{ev.location_city} &bull; {ev.notes}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      ) : (
        <EmptyState title="Enter a tracking ID above" subtitle="Track shipment milestones, corridor map, and estimated delivery time." />
      )}
    </div>
  );
}
