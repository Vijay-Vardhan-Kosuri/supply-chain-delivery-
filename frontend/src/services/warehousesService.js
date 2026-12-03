import api from "./api";
export const warehousesService = {
  list: () => api.get("/warehouses/"),
  performance: (id) => api.get(`/warehouses/${id}/performance/`),
};
