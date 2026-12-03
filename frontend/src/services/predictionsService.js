import api from "./api";
export const predictionsService = {
  predictTime: (payload) => api.post("/predictions/predict-time/", payload),
  predictDelay: (payload) => api.post("/predictions/predict-delay/", payload),
  models: (params) => api.get("/predictions/models/", { params }),
  train: (payload) => api.post("/predictions/train/", payload),
  history: () => api.get("/predictions/history/"),
};
