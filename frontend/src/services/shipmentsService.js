import api from "./api";
export const shipmentsService = {
  list: (params) => api.get("/shipments/", { params }),
  create: (payload) => api.post("/shipments/", payload),
  track: (trackingId) => api.get(`/shipments/track/${encodeURIComponent(trackingId)}/`),
  updateStatus: (id, payload) => api.post(`/shipments/${id}/update_status/`, payload),
  assign: (id, payload) => api.post(`/shipments/${id}/assign/`, payload),
};
