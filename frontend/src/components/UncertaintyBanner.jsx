import React from "react";
export default function UncertaintyBanner({ lowerHrs, upperHrs, note }) {
  return (
    <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-900">
      <span className="font-semibold">80% Calibrated Range:</span> <span className="font-mono">{lowerHrs}h &ndash; {upperHrs}h</span>
      {note && <p className="text-[11px] text-amber-800 mt-1">{note}</p>}
    </div>
  );
}
