import React from "react";
export default function CorridorComparisonCard({ primary, alternative }) {
  if (!primary) return null;
  return (
    <div className="space-y-2 text-xs">
      <div className="p-2.5 bg-red-50 border border-red-200 rounded-lg">Primary: {primary.distance_km} km ({primary.estimated_freeflow_hrs}h)</div>
      {alternative && <div className="p-2.5 bg-blue-50 border border-blue-200 rounded-lg">Alternative: {alternative.distance_km} km ({alternative.estimated_freeflow_hrs}h)</div>}
    </div>
  );
}
