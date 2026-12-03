import React from "react";
export default function PaginationBar({ page, totalCount, pageSize = 20, currentCount, onPrev, onNext }) {
  return (
    <div className="px-4 py-3 border-t border-slate-200 flex items-center justify-between text-xs text-slate-600">
      <span>Showing {currentCount} of {totalCount} records</span>
      <div className="flex gap-2">
        <button disabled={page <= 1} onClick={onPrev} className="px-3 py-1 rounded border border-slate-200 disabled:opacity-40">Previous</button>
        <span className="px-2 py-1 font-mono">Page {page}</span>
        <button disabled={currentCount < pageSize} onClick={onNext} className="px-3 py-1 rounded border border-slate-200 disabled:opacity-40">Next</button>
      </div>
    </div>
  );
}
