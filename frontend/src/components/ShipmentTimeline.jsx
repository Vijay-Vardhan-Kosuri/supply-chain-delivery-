import React from "react";
export default function ShipmentTimeline({ events = [] }) {
  return (
    <div className="space-y-3 border-l-2 border-slate-200 pl-4">
      {events.map((ev) => (
        <div key={ev.id} className="relative">
          <div className="w-2.5 h-2.5 rounded-full bg-red-600 absolute -left-[21px] top-1" />
          <div className="flex items-center justify-between text-xs">
            <span className="font-bold text-slate-900">{ev.status}</span>
            <span className="font-mono text-slate-400">{new Date(ev.timestamp).toLocaleString()}</span>
          </div>
          <p className="text-xs text-slate-600 mt-0.5">{ev.location_city} &mdash; {ev.notes}</p>
        </div>
      ))}
    </div>
  );
}
