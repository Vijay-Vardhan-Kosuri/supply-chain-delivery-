import React from "react";
export default function AlertSeverityBadge({ severity }) {
  const cls = severity === "HIGH" || severity === "CRITICAL" ? "bg-red-50 text-red-700 border-red-200" : "bg-amber-50 text-amber-700 border-amber-200";
  return <span className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${cls}`}>{severity}</span>;
}
