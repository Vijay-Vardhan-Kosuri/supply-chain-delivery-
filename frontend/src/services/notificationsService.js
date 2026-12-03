import api from "./api";
export const notificationsService = {
  feed: () => api.get("/notifications/feed/"),
  markRead: (id) => api.post(`/notifications/feed/${id}/mark_read/`),
  alerts: () => api.get("/notifications/alerts/"),
  resolveAlert: (id, notes) => api.post(`/notifications/alerts/${id}/resolve/`, { resolution_notes: notes }),
};
