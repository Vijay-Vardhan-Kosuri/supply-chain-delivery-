import React from "react";
export default function PodPreviewBox({ note, verified }) {
  return (
    <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg text-xs">
      <div className="font-semibold text-slate-800">Proof of Delivery: {verified ? "Verified" : "Pending"}</div>
      <p className="text-slate-600 mt-1">{note || "No delivery remarks recorded."}</p>
    </div>
  );
}
