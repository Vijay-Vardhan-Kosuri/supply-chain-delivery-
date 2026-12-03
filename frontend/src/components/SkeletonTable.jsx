import React from "react";
export default function SkeletonTable({ rows = 5 }) {
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-3 animate-pulse">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-8 bg-slate-100 rounded" />
      ))}
    </div>
  );
}
