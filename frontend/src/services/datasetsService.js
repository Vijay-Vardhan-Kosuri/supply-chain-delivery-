import api from "./api";
export const datasetsService = {
  list: () => api.get("/datasets/"),
  preview: (id) => api.get(`/datasets/${id}/preview/`),
  preprocess: (id) => api.post(`/datasets/${id}/preprocess/`),
  explore: (id) => api.get(`/datasets/${id}/explore/`),
};
