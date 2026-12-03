import api from "./api";
export const fleetService = {
  vehicles: () => api.get("/fleet/vehicles/"),
  utilization: () => api.get("/fleet/vehicles/utilization/"),
  agents: () => api.get("/fleet/agents/"),
  routes: () => api.get("/routes/list/"),
  routeIntelligence: () => api.get("/routes/intelligence/"),
};
