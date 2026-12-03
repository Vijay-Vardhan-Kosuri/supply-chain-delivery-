export function formatDurationHrs(hrs) {
  if (hrs == null || Number.isNaN(Number(hrs))) return "—";
  return `${Number(hrs).toFixed(1)}h`;
}
export function formatDistanceKm(km) {
  if (km == null || Number.isNaN(Number(km))) return "—";
  return `${Number(km).toFixed(1)} km`;
}
