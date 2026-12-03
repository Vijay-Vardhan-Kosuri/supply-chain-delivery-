import React from "react";
export default function BottleneckMeter({ utilizationPct = 0 }) {
  const pct = Math.min(100, Math.max(0, Number(utilizationPct)));
  const barClass = pct > 85 ? "bg-red-600" : pct > 70 ? "bg-amber-500" : "bg-emerald-600";
  return (
    <div className="w-full h-2 bg-slate-200 rounded-full overflow-hidden">
      <div className={`h-full ${barClass}`} style={{ width: `${pct}%` }} />
    </div>
  );
}
