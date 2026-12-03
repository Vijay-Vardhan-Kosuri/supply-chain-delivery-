import React from "react";
export default function DatasetQualityCard({ qualityScore, rowCount, duplicateRows, isSynthetic }) {
  return (
    <div className="p-4 bg-white border border-slate-200 rounded-xl flex items-center justify-between text-xs">
      <div>
        <div className="font-bold text-slate-900">Quality Score: <span className="font-mono text-emerald-700">{qualityScore}%</span></div>
        <div className="text-slate-500 mt-0.5">{rowCount} rows &bull; {duplicateRows} duplicates</div>
      </div>
      {isSynthetic && <span className="px-2 py-0.5 bg-amber-50 text-amber-800 border border-amber-200 rounded-full font-semibold">Synthetic Benchmark</span>}
    </div>
  );
}
