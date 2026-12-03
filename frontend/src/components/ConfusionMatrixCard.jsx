import React from "react";
export default function ConfusionMatrixCard({ matrix }) {
  if (!matrix) return null;
  return (
    <div className="grid grid-cols-2 gap-2 text-xs font-mono">
      <div className="p-2.5 bg-emerald-50 border border-emerald-200 rounded">TN: {matrix.tn}</div>
      <div className="p-2.5 bg-amber-50 border border-amber-200 rounded">FP: {matrix.fp}</div>
      <div className="p-2.5 bg-amber-50 border border-amber-200 rounded">FN: {matrix.fn}</div>
      <div className="p-2.5 bg-emerald-50 border border-emerald-200 rounded">TP: {matrix.tp}</div>
    </div>
  );
}
