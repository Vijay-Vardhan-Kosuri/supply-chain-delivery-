import React from "react";
import { Download } from "lucide-react";
export default function ExportActionMenu({ onExport }) {
  return (
    <div className="flex items-center gap-2">
      {["csv", "xlsx", "pdf"].map((fmt) => (
        <button key={fmt} onClick={() => onExport(fmt)} className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-slate-200 rounded-lg text-xs font-semibold text-slate-700 hover:bg-slate-50 uppercase">
          <Download className="w-3.5 h-3.5" /> {fmt}
        </button>
      ))}
    </div>
  );
}
