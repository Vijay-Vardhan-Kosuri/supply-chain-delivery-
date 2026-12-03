import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("logisense_access");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshPromise = null;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original?._retry && !original?.url?.includes("/accounts/auth/login")) {
      const refresh = localStorage.getItem("logisense_refresh");
      if (refresh) {
        original._retry = true;
        try {
          if (!refreshPromise) {
            refreshPromise = axios.post(`${API_BASE_URL}/accounts/auth/refresh/`, { refresh }).finally(() => {
              refreshPromise = null;
            });
          }
          const res = await refreshPromise;
          localStorage.setItem("logisense_access", res.data.access);
          if (res.data.refresh) {
            localStorage.setItem("logisense_refresh", res.data.refresh);
          }
          original.headers.Authorization = `Bearer ${res.data.access}`;
          return api(original);
        } catch {
          localStorage.removeItem("logisense_access");
          localStorage.removeItem("logisense_refresh");
          localStorage.removeItem("logisense_user");
          window.dispatchEvent(new Event("logisense:session-expired"));
        }
      }
    }
    return Promise.reject(error);
  }
);

export function extractApiError(err, fallback = "An unexpected error occurred.") {
  const data = err?.response?.data;
  if (!data) return err?.message || fallback;
  if (typeof data.message === "string") return data.message;
  if (typeof data.detail === "string") return data.detail;
  if (typeof data === "object") {
    const firstKey = Object.keys(data)[0];
    if (firstKey && Array.isArray(data[firstKey])) {
      return `${firstKey}: ${data[firstKey][0]}`;
    }
    if (firstKey && typeof data[firstKey] === "string") {
      return `${firstKey}: ${data[firstKey]}`;
    }
  }
  return fallback;
}

export default api;
