import api from "./api";
export const adminService = {
  users: () => api.get("/accounts/users/"),
  roles: () => api.get("/rbac/roles/"),
  auditLogs: () => api.get("/audit/"),
  systemHealth: () => api.get("/analytics/system-health/"),
  thresholds: () => api.get("/predictions/thresholds/"),
};
