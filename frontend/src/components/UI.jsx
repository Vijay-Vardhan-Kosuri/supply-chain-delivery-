import React from "react";
import { AlertTriangle, Inbox, Loader2, X } from "lucide-react";

export function PageHeader({ title, subtitle, badge, actions }) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
      <div>
        <div className="flex items-center gap-2.5">
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-slate-900">{title}</h1>
          {badge && (
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-red-50 text-red-700 border border-red-200">
              {badge}
            </span>
          )}
        </div>
        {subtitle && <p className="text-sm text-slate-500 mt-1">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
    </div>
  );
}

export function KpiCard({ title, value, subtitle, icon: Icon, trend, tone = "slate" }) {
  const toneMap = {
    slate: "bg-slate-100 text-slate-700",
    red: "bg-red-50 text-red-600",
    emerald: "bg-emerald-50 text-emerald-600",
    blue: "bg-blue-50 text-blue-600",
    amber: "bg-amber-50 text-amber-600",
  };
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm hover:border-slate-300 transition-colors">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</p>
          <p className="text-2xl font-bold text-slate-900 mt-1.5 font-mono">{value ?? "—"}</p>
          {subtitle && <p className="text-xs text-slate-500 mt-1">{subtitle}</p>}
        </div>
        {Icon && (
          <div className={`p-2.5 rounded-lg ${toneMap[tone] || toneMap.slate}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
      {trend && <div className="mt-3 pt-2.5 border-t border-slate-100 text-xs text-slate-600">{trend}</div>}
    </div>
  );
}

export function StatusBadge({ status }) {
  const map = {
    Delivered: "bg-emerald-50 text-emerald-700 border-emerald-200",
    "On-Time": "bg-emerald-50 text-emerald-700 border-emerald-200",
    ACTIVE: "bg-emerald-50 text-emerald-700 border-emerald-200",
    AVAILABLE: "bg-emerald-50 text-emerald-700 border-emerald-200",
    RESOLVED: "bg-emerald-50 text-emerald-700 border-emerald-200",
    VALIDATED: "bg-emerald-50 text-emerald-700 border-emerald-200",
    CLEANED: "bg-blue-50 text-blue-700 border-blue-200",
    "In Transit": "bg-blue-50 text-blue-700 border-blue-200",
    "Out for Delivery": "bg-indigo-50 text-indigo-700 border-indigo-200",
    ON_ROUTE: "bg-blue-50 text-blue-700 border-blue-200",
    ON_DELIVERY: "bg-blue-50 text-blue-700 border-blue-200",
    "At Origin Hub": "bg-sky-50 text-sky-700 border-sky-200",
    "At Destination Hub": "bg-sky-50 text-sky-700 border-sky-200",
    "Picked Up": "bg-cyan-50 text-cyan-700 border-cyan-200",
    "Pickup Scheduled": "bg-slate-100 text-slate-700 border-slate-200",
    "Shipment Created": "bg-slate-100 text-slate-700 border-slate-200",
    Delayed: "bg-amber-50 text-amber-700 border-amber-200",
    MAINTENANCE: "bg-amber-50 text-amber-700 border-amber-200",
    ACKNOWLEDGED: "bg-amber-50 text-amber-700 border-amber-200",
    EVALUATED: "bg-amber-50 text-amber-700 border-amber-200",
    "Delivery Attempt Failed": "bg-red-50 text-red-700 border-red-200",
    "Returned to Origin": "bg-rose-50 text-rose-700 border-rose-200",
    DISRUPTED: "bg-red-50 text-red-700 border-red-200",
    OPEN: "bg-red-50 text-red-700 border-red-200",
    INACTIVE: "bg-slate-100 text-slate-500 border-slate-200",
  };
  const cls = map[status] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${cls}`}>
      {status}
    </span>
  );
}

export function RiskBadge({ risk }) {
  const cls =
    risk === "High Risk" || risk === "HIGH" || risk === "CRITICAL"
      ? "bg-red-50 text-red-700 border-red-200"
      : risk === "Medium Risk" || risk === "MEDIUM"
      ? "bg-amber-50 text-amber-700 border-amber-200"
      : "bg-emerald-50 text-emerald-700 border-emerald-200";
  return <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${cls}`}>{risk}</span>;
}

export function LoadingState({ label = "Loading operational data..." }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-slate-500">
      <Loader2 className="w-7 h-7 animate-spin text-red-600 mb-2.5" />
      <p className="text-sm font-medium">{label}</p>
    </div>
  );
}

export function ErrorBanner({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="bg-red-50 border border-red-200 rounded-xl p-4 flex items-center justify-between gap-4 text-red-800 mb-5">
      <div className="flex items-center gap-3 text-sm">
        <AlertTriangle className="w-5 h-5 text-red-600 shrink-0" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="px-3 py-1.5 text-xs font-semibold bg-white border border-red-300 rounded-lg hover:bg-red-100"
        >
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title = "No records found", subtitle = "Try adjusting your search or filter criteria.", action }) {
  return (
    <div className="flex flex-col items-center justify-center py-14 px-4 text-center bg-white border border-dashed border-slate-300 rounded-xl">
      <div className="w-11 h-11 rounded-full bg-slate-100 flex items-center justify-center text-slate-400 mb-3">
        <Inbox className="w-5 h-5" />
      </div>
      <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
      <p className="text-xs text-slate-500 mt-1 max-w-sm">{subtitle}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function Modal({ open, onClose, title, children, maxWidth = "max-w-xl" }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      <div className={`bg-white rounded-2xl border border-slate-200 shadow-2xl w-full ${maxWidth} max-h-[90vh] flex flex-col`}>
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200">
          <h3 className="text-base font-bold text-slate-900">{title}</h3>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100">
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="p-6 overflow-y-auto">{children}</div>
      </div>
    </div>
  );
}

export function Card({ title, subtitle, actions, children, className = "" }) {
  return (
    <div className={`bg-white border border-slate-200 rounded-xl shadow-sm ${className}`}>
      {(title || actions) && (
        <div className="px-5 py-4 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            {title && <h2 className="text-sm font-bold text-slate-900">{title}</h2>}
            {subtitle && <p className="text-xs text-slate-500 mt-0.5">{subtitle}</p>}
          </div>
          {actions && <div className="flex items-center gap-2">{actions}</div>}
        </div>
      )}
      <div className="p-5">{children}</div>
    </div>
  );
}
