import React from "react";
import { CircleMarker, MapContainer, Polyline, Popup, TileLayer } from "react-leaflet";

/**
 * Interactive OpenStreetMap / Leaflet Map Component.
 * Supports shipment origin-destination routes, high-risk zone circles, and hub markers.
 */
export default function LogisticsMap({
  center = [22.5, 79.0],
  zoom = 5,
  height = "380px",
  shipments = [],
  zones = [],
  hotspots = [],
  polylines = [],
}) {
  return (
    <div style={{ height }} className="w-full rounded-xl overflow-hidden border border-slate-200 bg-slate-100">
      <MapContainer center={center} zoom={zoom} style={{ height: "100%", width: "100%" }} scrollWheelZoom={true}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {/* Route Polylines */}
        {polylines.map((line, idx) => (
          <Polyline
            key={`poly-${idx}`}
            positions={line.positions}
            pathOptions={{
              color: line.color || "#dc2626",
              weight: line.weight || 3,
              opacity: 0.85,
              dashArray: line.dashed ? "6 6" : undefined,
            }}
          >
            {line.label && <Popup>{line.label}</Popup>}
          </Polyline>
        ))}

        {/* Shipment Destination Markers */}
        {shipments.map((s, idx) => (
          <CircleMarker
            key={s.tracking_id || `shp-${idx}`}
            center={[s.destination_lat, s.destination_lon]}
            radius={5}
            pathOptions={{
              color: s.is_delayed ? "#dc2626" : s.status === "Delivered" ? "#059669" : "#2563eb",
              fillColor: s.is_delayed ? "#ef4444" : s.status === "Delivered" ? "#10b981" : "#3b82f6",
              fillOpacity: 0.75,
              weight: 1.5,
            }}
          >
            <Popup>
              <div className="text-xs space-y-1">
                <p className="font-bold font-mono">{s.tracking_id}</p>
                <p>
                  {s.origin_city} &rarr; {s.destination_city}
                </p>
                <p>
                  Status: <span className="font-semibold">{s.status}</span>
                </p>
                {s.priority && <p>Priority: {s.priority}</p>}
              </div>
            </Popup>
          </CircleMarker>
        ))}

        {/* K-Means High-Risk Zone Circles */}
        {zones.map((z) => {
          const color = z.risk_level === "High Risk" ? "#dc2626" : z.risk_level === "Medium Risk" ? "#d97706" : "#059669";
          return (
            <CircleMarker
              key={z.zone_id}
              center={[z.center_lat, z.center_lon]}
              radius={Math.max(10, Math.min(26, Math.round(z.risk_score / 2.5)))}
              pathOptions={{ color, fillColor: color, fillOpacity: 0.32, weight: 2 }}
            >
              <Popup>
                <div className="text-xs space-y-1">
                  <p className="font-bold">
                    {z.zone_id} &bull; {z.primary_city}
                  </p>
                  <p>
                    Risk Level: <span className="font-semibold">{z.risk_level}</span> ({z.risk_score}/100)
                  </p>
                  <p>Delay Rate: {z.delay_rate_pct}% | Failure Rate: {z.failure_rate_pct}%</p>
                  <p>Volume: {z.total_shipments} shipments</p>
                </div>
              </Popup>
            </CircleMarker>
          );
        })}

        {/* DBSCAN Hotspot Markers */}
        {hotspots.map((h) => (
          <CircleMarker
            key={h.hotspot_id}
            center={[h.center_lat, h.center_lon]}
            radius={8}
            pathOptions={{ color: "#991b1b", fillColor: "#dc2626", fillOpacity: 0.85, weight: 2 }}
          >
            <Popup>
              <div className="text-xs space-y-1">
                <p className="font-bold text-red-700">{h.hotspot_id} (DBSCAN Cluster)</p>
                <p>
                  {h.city} ({h.region})
                </p>
                <p>
                  Incidents: {h.incident_count} (Delayed: {h.delayed_count}, Failed: {h.failed_count})
                </p>
              </div>
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </div>
  );
}
