import React, { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bell,
  Building2,
  Clock,
  Cpu,
  Database,
  FileSpreadsheet,
  GitBranch,
  History,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Navigation,
  Package,
  Radar,
  Route as RouteIcon,
  Search,
  Settings,
  Shield,
  Sliders,
  Truck,
  UserCheck,
  Users,
  Warehouse,
  X,
} from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import api from "../services/api";

const NAV_GROUPS = [
  {
    label: "OVERVIEW",
    items: [
      { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard, perms: [] },
    ],
  },
  {
    label: "LOGISTICS OPERATIONS",
    items: [
      { to: "/shipments", label: "Shipments", icon: Package, perms: ["shipments.view"] },
      { to: "/tracking", label: "Shipment Tracking", icon: Navigation, perms: ["shipments.view"] },
      { to: "/deliveries", label: "Delivery Operations", icon: UserCheck, perms: ["deliveries.view"] },
      { to: "/routes", label: "Route Management", icon: RouteIcon, perms: ["routes.view"] },
      { to: "/fleet", label: "Fleet Management", icon: Truck, perms: ["fleet.view"] },
      { to: "/warehouses", label: "Warehouse Management", icon: Warehouse, perms: ["warehouses.view"] },
      { to: "/agents", label: "Delivery Agents", icon: Users, perms: ["agents.view"] },
    ],
  },
  {
    label: "INTELLIGENCE",
    items: [
      { to: "/intelligence/delivery-time", label: "Delivery Time Prediction", icon: Clock, perms: ["predictions.run"] },
      { to: "/intelligence/delay-risk", label: "Delay Prediction", icon: AlertTriangle, perms: ["predictions.run"] },
      { to: "/intelligence/routes", label: "Route Intelligence", icon: Radar, perms: ["intelligence.routes"] },
      { to: "/intelligence/high-risk-zones", label: "High-Risk Zones", icon: MapPin, perms: ["intelligence.zones"] },
      { to: "/intelligence/performance", label: "Performance Analytics", icon: BarChart3, perms: ["analytics.view"] },
    ],
  },
  {
    label: "DATA SCIENCE",
    items: [
      { to: "/data-science/datasets", label: "Dataset Management", icon: Database, perms: ["datasets.view"] },
      { to: "/data-science/exploration", label: "Data Exploration", icon: Activity, perms: ["datasets.view"] },
      { to: "/data-science/training", label: "Model Training", icon: Cpu, perms: ["ml.view"] },
      { to: "/data-science/evaluation", label: "Model Evaluation", icon: GitBranch, perms: ["ml.view"] },
      { to: "/data-science/predictions", label: "Prediction History", icon: History, perms: ["ml.view"] },
    ],
  },
  {
    label: "MANAGEMENT",
    items: [
      { to: "/management/users", label: "User Management", icon: Users, perms: ["users.view"] },
      { to: "/management/roles", label: "Role & Permissions", icon: Shield, perms: ["roles.view"] },
      { to: "/management/organizations", label: "Organization Management", icon: Building2, perms: ["organizations.view"] },
      { to: "/notifications", label: "Notifications & Alerts", icon: Bell, perms: [] },
      { to: "/management/reports", label: "Reports", icon: FileSpreadsheet, perms: ["reports.export"] },
      { to: "/management/audit-logs", label: "Audit Logs", icon: Sliders, perms: ["audit.view"] },
      { to: "/management/settings", label: "System Settings", icon: Settings, perms: ["settings.manage"] },
    ],
  },
];

export default function AppShell() {
  const { user, logout, hasAnyPermission } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [quickTrack, setQuickTrack] = useState("");
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let active = true;
    api
      .get("/notifications/feed/")
      .then((res) => {
        if (!active) return;
        const rows = res.data?.results || res.data || [];
        setUnreadCount(rows.filter((n) => !n.is_read).length);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const handleQuickTrack = (e) => {
    e.preventDefault();
    const tid = quickTrack.trim();
    if (!tid) return;
    navigate(`/tracking?id=${encodeURIComponent(tid)}`);
    setQuickTrack("");
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const initials = (user?.full_name || "LS")
    .split(" ")
    .map((w) => w[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  const SidebarContent = (
    <div className="flex flex-col h-full bg-ink-950 text-slate-300 select-none">
      {/* Brand Header */}
      <div className="h-16 px-5 flex items-center justify-between border-b border-slate-800/80 shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-red-600 to-red-700 flex items-center justify-center shadow-lg shadow-red-900/30">
            <Truck className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="text-sm font-extrabold tracking-tight text-white leading-none">
              LOGI<span className="text-red-500">SENSE</span>
            </div>
            <div className="text-[10px] font-medium uppercase tracking-widest text-slate-400 mt-1">
              Intelligence
            </div>
          </div>
        </div>
        <button
          onClick={() => setSidebarOpen(false)}
          className="lg:hidden p-1 text-slate-400 hover:text-white"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Navigation Groups */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-6">
        {NAV_GROUPS.map((group) => {
          const visibleItems = group.items.filter((item) => hasAnyPermission(item.perms));
          if (!visibleItems.length) return null;
          return (
            <div key={group.label}>
              <div className="px-3 mb-2 text-[10px] font-bold uppercase tracking-wider text-slate-500">
                {group.label}
              </div>
              <div className="space-y-0.5">
                {visibleItems.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      onClick={() => setSidebarOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-3 px-3 py-2 rounded-lg text-[13px] font-medium transition-all ${
                          isActive
                            ? "bg-red-600 text-white shadow-sm shadow-red-950/50"
                            : "text-slate-300 hover:bg-slate-800/70 hover:text-white"
                        }`
                      }
                    >
                      <Icon className="w-4 h-4 shrink-0" />
                      <span className="truncate">{item.label}</span>
                    </NavLink>
                  );
                })}
              </div>
            </div>
          );
        })}
      </nav>

      {/* Bottom User Role Strip */}
      <div className="p-3 border-t border-slate-800/80 shrink-0">
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-3 flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-red-600/20 border border-red-500/30 text-red-400 font-bold text-xs flex items-center justify-center shrink-0">
            {initials}
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-xs font-semibold text-white truncate">{user?.full_name}</p>
            <p className="text-[11px] text-slate-400 truncate">{user?.role_name}</p>
          </div>
          <button
            onClick={handleLogout}
            title="Sign Out"
            className="p-1.5 rounded-lg text-slate-400 hover:text-red-400 hover:bg-slate-800 transition-colors"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="h-screen flex overflow-hidden bg-slate-50">
      {/* Desktop Fixed Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 h-full border-r border-slate-200">{SidebarContent}</aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-950/60" onClick={() => setSidebarOpen(false)} />
          <aside className="relative w-64 max-w-[80vw] h-full z-10">{SidebarContent}</aside>
        </div>
      )}

      {/* Main Column */}
      <div className="flex-1 flex flex-col min-w-0 h-full overflow-hidden">
        {/* Topbar */}
        <header className="h-16 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between gap-4 shrink-0">
          <div className="flex items-center gap-3 flex-1 max-w-xl">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
            >
              <Menu className="w-5 h-5" />
            </button>

            <form onSubmit={handleQuickTrack} className="relative flex-1 max-w-md hidden sm:block">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={quickTrack}
                onChange={(e) => setQuickTrack(e.target.value)}
                placeholder="Track shipment by ID (e.g. LGS-2026-10110)..."
                className="w-full pl-9 pr-4 py-1.5 text-sm bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-500/20 focus:border-red-500"
              />
            </form>
          </div>

          <div className="flex items-center gap-3">
            <span className="hidden md:inline-flex items-center px-2.5 py-1 rounded-md text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200">
              {user?.role_name}
            </span>

            <NavLink
              to="/notifications"
              className="relative p-2 rounded-lg text-slate-600 hover:bg-slate-100 transition-colors"
              title="Notifications & Alerts"
            >
              <Bell className="w-5 h-5" />
              {unreadCount > 0 && (
                <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-red-600 ring-2 ring-white" />
              )}
            </NavLink>

            <NavLink
              to="/profile"
              className="flex items-center gap-2 pl-2 pr-3 py-1 rounded-lg hover:bg-slate-100 transition-colors"
            >
              <div className="w-7 h-7 rounded-full bg-slate-900 text-white text-xs font-bold flex items-center justify-center">
                {initials}
              </div>
              <span className="hidden sm:inline text-xs font-semibold text-slate-700 max-w-[120px] truncate">
                {user?.full_name}
              </span>
            </NavLink>
          </div>
        </header>

        {/* Independently Scrollable Main Content */}
        <main className="flex-1 overflow-y-auto p-4 sm:p-6 lg:p-8">
          <div className="max-w-[1440px] mx-auto">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
