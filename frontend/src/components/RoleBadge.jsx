import React from "react";
export default function RoleBadge({ roleName }) {
  return (
    <span className="inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-semibold bg-slate-100 text-slate-800 border border-slate-200">
      {roleName || "User"}
    </span>
  );
}
