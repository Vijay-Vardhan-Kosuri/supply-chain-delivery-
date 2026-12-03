import api from "./api";
export const analyticsService = {
  dashboard: (params) => api.get("/analytics/dashboard/", { params }),
  highRiskZones: () => api.get("/analytics/high-risk-zones/"),
  performance: () => api.get("/analytics/performance/"),
  exportReport: (fmt) => api.get(`/analytics/export/?export_format=${fmt}`, { responseType: "blob" }),
};
