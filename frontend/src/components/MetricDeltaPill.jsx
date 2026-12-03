import React from "react";
export default function MetricDeltaPill({ delta, unit = "%" }) {
  const pos = Number(delta) >= 0;
  return (
    <span className={`text-[11px] font-mono font-semibold px-2 py-0.5 rounded ${pos ? "bg-emerald-50 text-emerald-700" : "bg-red-50 text-red-700"}`}>
      {pos ? "+" : ""}{delta}{unit}
    </span>
  );
}
