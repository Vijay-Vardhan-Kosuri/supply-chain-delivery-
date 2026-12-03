export const STATUS_BADGE_MAP = {
  Delivered: "bg-emerald-50 text-emerald-700 border-emerald-200",
  "In Transit": "bg-blue-50 text-blue-700 border-blue-200",
  Delayed: "bg-amber-50 text-amber-700 border-amber-200",
  "Delivery Attempt Failed": "bg-red-50 text-red-700 border-red-200",
};
export function getStatusBadgeClass(status) {
  return STATUS_BADGE_MAP[status] || "bg-slate-100 text-slate-700 border-slate-200";
}
