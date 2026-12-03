import React, { useCallback, useEffect, useState } from "react";
import { Bell, Building2, Check, Download, FileSpreadsheet, Plus, Shield, Sliders, Users } from "lucide-react";
import { Card, EmptyState, ErrorBanner, KpiCard, LoadingState, Modal, PageHeader, RiskBadge, StatusBadge } from "../components/UI";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import api, { extractApiError } from "../services/api";

export function UserManagementPage() {
  const { user: currentUser } = useAuth();
  const toast = useToast();
  const [users, setUsers] = useState([]);
  const [roles, setRoles] = useState([]);
  const [orgs, setOrgs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [createOpen, setCreateOpen] = useState(false);
  const [form, setForm] = useState({ email: "", full_name: "", phone: "", password: "", role_code: "OPERATIONS_MANAGER", organization: "" });

  const isSuperAdmin = currentUser?.is_superuser || currentUser?.role_code === "SUPER_ADMIN";

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [uRes, rRes, oRes] = await Promise.all([
        api.get("/accounts/users/"),
        api.get("/rbac/roles/"),
        api.get("/organizations/companies/"),
      ]);
      setUsers(uRes.data?.results || uRes.data || []);
      setRoles(rRes.data || []);
      const orgList = oRes.data || [];
      setOrgs(orgList);
      if (orgList.length) setForm((f) => ({ ...f, organization: orgList[0].id }));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const createUser = async (e) => {
    e.preventDefault();
    try {
      await api.post("/accounts/users/", form);
      toast.success("User account created.");
      setCreateOpen(false);
      setForm({ email: "", full_name: "", phone: "", password: "", role_code: "OPERATIONS_MANAGER", organization: orgs[0]?.id || "" });
      load();
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const toggleActive = async (id) => {
    try {
      await api.post(`/accounts/users/${id}/toggle_active/`);
      toast.success("User status updated.");
      load();
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="User Management"
        subtitle="Manage enterprise user accounts, role assignments, and activation status"
        actions={
          isSuperAdmin && (
            <button onClick={() => setCreateOpen(true)} className="inline-flex items-center gap-1.5 px-4 py-2 bg-red-600 hover:bg-red-700 text-white text-xs font-semibold rounded-lg">
              <Plus className="w-4 h-4" /> Create User
            </button>
          )
        }
      />
      {loading ? (
        <LoadingState />
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
          <table className="w-full text-left text-sm border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b text-[11px] font-bold uppercase text-slate-500">
                <th className="py-3 px-4">User</th>
                <th className="py-3 px-4">Role</th>
                <th className="py-3 px-4">Organization / Scope</th>
                <th className="py-3 px-4">Status</th>
                {isSuperAdmin && <th className="py-3 px-4 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4">
                    <div className="font-semibold text-slate-900">{u.full_name}</div>
                    <div className="text-xs font-mono text-slate-500">{u.email}</div>
                  </td>
                  <td className="py-3 px-4 text-xs font-semibold">{u.role_name}</td>
                  <td className="py-3 px-4 text-xs text-slate-600">{u.organization_name || "Global"} {u.region_name ? `• ${u.region_name}` : ""} {u.warehouse_name ? `• ${u.warehouse_name}` : ""}</td>
                  <td className="py-3 px-4"><StatusBadge status={u.is_active ? "ACTIVE" : "INACTIVE"} /></td>
                  {isSuperAdmin && (
                    <td className="py-3 px-4 text-right">
                      {u.id !== currentUser?.id && (
                        <button onClick={() => toggleActive(u.id)} className="px-3 py-1 text-xs font-semibold border border-slate-200 rounded-md hover:bg-slate-100">
                          {u.is_active ? "Deactivate" : "Activate"}
                        </button>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Create Enterprise Account">
        <form onSubmit={createUser} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Full Name</label>
              <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="w-full px-3 py-2 text-sm border rounded-lg" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Email</label>
              <input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full px-3 py-2 text-sm border rounded-lg" />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Role</label>
              <select value={form.role_code} onChange={(e) => setForm({ ...form, role_code: e.target.value })} className="w-full px-3 py-2 text-sm border rounded-lg">
                {roles.map((r) => <option key={r.id} value={r.code}>{r.name}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Temporary Password</label>
              <input required type="password" minLength={8} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="w-full px-3 py-2 text-sm border rounded-lg" />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="px-4 py-2 text-xs font-semibold border rounded-lg">Cancel</button>
            <button type="submit" className="px-4 py-2 text-xs font-semibold bg-red-600 text-white rounded-lg">Create User</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

export function RolePermissionsPage() {
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/rbac/roles/").then((res) => setRoles(res.data || [])).finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-5">
      <PageHeader title="Role & Permission Matrix" subtitle="Hierarchical RBAC architecture enforced at every backend API endpoint" />
      {roles.map((r) => (
        <Card key={r.id} title={`${r.name} (${r.code})`} subtitle={`${r.description} • Hierarchy Level ${r.hierarchy_level} • ${r.user_count} users`}>
          <div className="flex flex-wrap gap-1.5">
            {(r.permissions || []).map((p) => (
              <span key={p.id} className="px-2.5 py-1 text-[11px] font-mono bg-slate-100 text-slate-700 rounded-md border border-slate-200">
                {p.codename}
              </span>
            ))}
          </div>
        </Card>
      ))}
    </div>
  );
}

export function OrganizationManagementPage() {
  const [orgs, setOrgs] = useState([]);
  const [branches, setBranches] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get("/organizations/companies/"), api.get("/organizations/branches/")])
      .then(([o, b]) => {
        setOrgs(o.data || []);
        setBranches(b.data?.results || b.data || []);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader title="Organization & Branch Network" subtitle="Enterprise logistics entities, regional corridors, and operational branches" />
      <div className="grid md:grid-cols-2 gap-4">
        {orgs.map((o) => (
          <Card key={o.id} title={o.name} subtitle={`Code: ${o.code} • HQ: ${o.headquarters_city}`} actions={<StatusBadge status={o.is_active ? "ACTIVE" : "INACTIVE"} />}>
            <div className="text-xs text-slate-600 space-y-1">
              <div>Regions: <span className="font-mono font-bold">{o.region_count}</span> &bull; Branches: <span className="font-mono font-bold">{o.branch_count}</span></div>
              <div>Contact: {o.contact_email} &bull; {o.contact_phone}</div>
            </div>
          </Card>
        ))}
      </div>

      <Card title="Operational Branches">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b text-slate-500 uppercase">
                <th className="py-2">Code</th>
                <th className="py-2">Branch Name</th>
                <th className="py-2">City</th>
                <th className="py-2">Region</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {branches.map((b) => (
                <tr key={b.id}>
                  <td className="py-2.5 font-mono font-bold">{b.code}</td>
                  <td className="py-2.5 font-semibold">{b.name}</td>
                  <td className="py-2.5">{b.city}</td>
                  <td className="py-2.5">{b.region_name}</td>
                  <td className="py-2.5"><StatusBadge status={b.is_active ? "ACTIVE" : "INACTIVE"} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

export function NotificationsAlertsPage() {
  const { hasPermission } = useAuth();
  const toast = useToast();
  const [notifs, setNotifs] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const nRes = await api.get("/notifications/feed/");
      setNotifs(nRes.data?.results || nRes.data || []);
      if (hasPermission("alerts.view")) {
        const aRes = await api.get("/notifications/alerts/");
        setAlerts(aRes.data?.results || aRes.data || []);
      }
    } finally {
      setLoading(false);
    }
  }, [hasPermission]);

  useEffect(() => {
    load();
  }, [load]);

  const markRead = async (id) => {
    await api.post(`/notifications/feed/${id}/mark_read/`);
    load();
  };

  const resolveAlert = async (id) => {
    try {
      await api.post(`/notifications/alerts/${id}/resolve/`, { resolution_notes: "Reviewed and resolved from Operations Alert Center." });
      toast.success("Operational alert resolved.");
      load();
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader title="Notifications & Operational Alerts" subtitle="In-app shipment updates and automated delay/exception escalations" />

      {hasPermission("alerts.view") && (
        <Card title="Operational Exception & Delay Alerts">
          {alerts.length === 0 ? (
            <EmptyState title="No active operational alerts" />
          ) : (
            <div className="space-y-3">
              {alerts.map((a) => (
                <div key={a.id} className="p-4 rounded-xl border border-slate-200 bg-slate-50 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <RiskBadge risk={a.severity} />
                      <StatusBadge status={a.status} />
                      <span className="text-sm font-bold text-slate-900">{a.title}</span>
                    </div>
                    <p className="text-xs text-slate-600 mt-1">{a.message}</p>
                    <p className="text-[11px] font-mono text-slate-400 mt-1">{new Date(a.created_at).toLocaleString()}</p>
                  </div>
                  {hasPermission("alerts.manage") && a.status !== "RESOLVED" && (
                    <button onClick={() => resolveAlert(a.id)} className="px-3 py-1.5 text-xs font-semibold bg-emerald-600 text-white rounded-lg inline-flex items-center gap-1 shrink-0">
                      <Check className="w-3.5 h-3.5" /> Resolve
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

      <Card title="Personal Notifications">
        {notifs.length === 0 ? (
          <EmptyState title="You're all caught up" />
        ) : (
          <div className="divide-y divide-slate-100">
            {notifs.map((n) => (
              <div key={n.id} className="py-3 flex items-center justify-between gap-4">
                <div>
                  <div className="text-sm font-semibold text-slate-900">{n.title}</div>
                  <div className="text-xs text-slate-600">{n.message}</div>
                </div>
                {!n.is_read && (
                  <button onClick={() => markRead(n.id)} className="px-2.5 py-1 text-xs font-semibold text-red-600 hover:bg-red-50 rounded">
                    Mark Read
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

export function ReportsPage() {
  const toast = useToast();
  const [downloading, setDownloading] = useState("");

  const download = async (fmt) => {
    setDownloading(fmt);
    try {
      const res = await api.get(`/analytics/export/?export_format=${fmt}`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement("a");
      a.href = url;
      a.download = `logisense_operational_report.${fmt}`;
      a.click();
      window.URL.revokeObjectURL(url);
      toast.success(`Downloaded ${fmt.toUpperCase()} report.`);
    } catch (err) {
      toast.error(extractApiError(err));
    } finally {
      setDownloading("");
    }
  };

  return (
    <div>
      <PageHeader title="Operational Reports & Exports" subtitle="Generate structured audit-logged exports from live database shipment records" />
      <div className="grid md:grid-cols-3 gap-6">
        {[
          { fmt: "csv", title: "CSV Operational Export", desc: "Raw tabular shipment lifecycle records compatible with BI & spreadsheet tools." },
          { fmt: "xlsx", title: "Excel Workbook (.xlsx)", desc: "Formatted openpyxl workbook with shipment corridors, SLA metrics, and durations." },
          { fmt: "pdf", title: "Executive PDF Summary", desc: "Print-ready ReportLab compliance document of active and historical shipments." },
        ].map((item) => (
          <Card key={item.fmt} title={item.title} subtitle={item.desc}>
            <button
              disabled={Boolean(downloading)}
              onClick={() => download(item.fmt)}
              className="mt-2 inline-flex items-center gap-2 px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold rounded-lg"
            >
              <Download className="w-4 h-4" />
              {downloading === item.fmt ? "Generating..." : `Export ${item.fmt.toUpperCase()}`}
            </button>
          </Card>
        ))}
      </div>
    </div>
  );
}

export function AuditLogsPage() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/audit/").then((res) => setLogs(res.data?.results || res.data || [])).finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <PageHeader title="System Security & Audit Logs" subtitle="Immutable trail of authentication, RBAC changes, ML deployments, and shipments" />
      {loading ? (
        <LoadingState />
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b text-slate-500 uppercase">
                <th className="py-3 px-4">Timestamp</th>
                <th className="py-3 px-4">Actor</th>
                <th className="py-3 px-4">Action</th>
                <th className="py-3 px-4">Resource</th>
                <th className="py-3 px-4">Description</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((l) => (
                <tr key={l.id} className="hover:bg-slate-50">
                  <td className="py-2.5 px-4 font-mono text-slate-500">{new Date(l.created_at).toLocaleString()}</td>
                  <td className="py-2.5 px-4 font-mono">{l.actor_email || "System"}</td>
                  <td className="py-2.5 px-4"><StatusBadge status={l.action} /></td>
                  <td className="py-2.5 px-4 font-semibold">{l.resource_type}</td>
                  <td className="py-2.5 px-4 text-slate-700">{l.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export function SystemSettingsPage() {
  const toast = useToast();
  const [cfg, setCfg] = useState(null);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    Promise.all([api.get("/predictions/thresholds/"), api.get("/analytics/system-health/")])
      .then(([c, h]) => {
        setCfg(c.data);
        setHealth(h.data);
      })
      .catch(() => {});
  }, []);

  const save = async (e) => {
    e.preventDefault();
    try {
      const res = await api.patch("/predictions/thresholds/", cfg);
      setCfg(res.data);
      toast.success("Platform thresholds updated.");
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  if (!cfg) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader title="Super Admin System Settings & Health" subtitle="Configure global ML risk thresholds, warehouse bottleneck limits, and inspect platform health" />

      {health && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <KpiCard title="Platform Status" value={health.status} tone="emerald" />
          <KpiCard title="Database Engine" value={health.database?.engine?.toUpperCase()} tone="blue" />
          <KpiCard title="Active Shipments" value={health.counts?.shipments} />
          <KpiCard title="ML Artifacts Loaded" value={Object.values(health.ml_artifacts || {}).filter(Boolean).length + " / 3"} tone="emerald" />
        </div>
      )}

      <Card title="Prediction & Bottleneck Threshold Configuration">
        <form onSubmit={save} className="grid md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Low Risk Max Probability (0-1)</label>
            <input type="number" step="0.01" min="0.05" max="0.9" value={cfg.low_risk_max_prob} onChange={(e) => setCfg({ ...cfg, low_risk_max_prob: parseFloat(e.target.value) })} className="w-full px-3 py-2 text-sm border rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">High Risk Min Probability (0-1)</label>
            <input type="number" step="0.01" min="0.1" max="0.95" value={cfg.high_risk_min_prob} onChange={(e) => setCfg({ ...cfg, high_risk_min_prob: parseFloat(e.target.value) })} className="w-full px-3 py-2 text-sm border rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Warehouse Bottleneck Processing (hrs)</label>
            <input type="number" step="0.1" value={cfg.warehouse_bottleneck_hrs} onChange={(e) => setCfg({ ...cfg, warehouse_bottleneck_hrs: parseFloat(e.target.value) })} className="w-full px-3 py-2 text-sm border rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Warehouse High Occupancy (%)</label>
            <input type="number" step="1" value={cfg.warehouse_high_util_pct} onChange={(e) => setCfg({ ...cfg, warehouse_high_util_pct: parseFloat(e.target.value) })} className="w-full px-3 py-2 text-sm border rounded-lg" />
          </div>
          <div className="md:col-span-2 flex justify-end">
            <button type="submit" className="px-5 py-2 bg-red-600 hover:bg-red-700 text-white text-xs font-semibold rounded-lg">
              Save Global Settings
            </button>
          </div>
        </form>
      </Card>
    </div>
  );
}
