import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import api from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const cached = localStorage.getItem("logisense_user");
      return cached ? JSON.parse(cached) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(Boolean(localStorage.getItem("logisense_access")));

  const refreshProfile = useCallback(async () => {
    const token = localStorage.getItem("logisense_access");
    if (!token) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const res = await api.get("/accounts/auth/me/");
      setUser(res.data);
      localStorage.setItem("logisense_user", JSON.stringify(res.data));
      return res.data;
    } catch {
      localStorage.removeItem("logisense_access");
      localStorage.removeItem("logisense_refresh");
      localStorage.removeItem("logisense_user");
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshProfile();
    const onExpired = () => {
      setUser(null);
      setLoading(false);
    };
    window.addEventListener("logisense:session-expired", onExpired);
    return () => window.removeEventListener("logisense:session-expired", onExpired);
  }, [refreshProfile]);

  const login = async (email, password) => {
    const res = await api.post("/accounts/auth/login/", { email, password });
    localStorage.setItem("logisense_access", res.data.access);
    localStorage.setItem("logisense_refresh", res.data.refresh);
    localStorage.setItem("logisense_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const registerCustomer = async (payload) => {
    const res = await api.post("/accounts/auth/register/", payload);
    localStorage.setItem("logisense_access", res.data.access);
    localStorage.setItem("logisense_refresh", res.data.refresh);
    localStorage.setItem("logisense_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    const refresh = localStorage.getItem("logisense_refresh");
    try {
      await api.post("/accounts/auth/logout/", { refresh });
    } catch {
      // Ignore network failure on logout
    } finally {
      localStorage.removeItem("logisense_access");
      localStorage.removeItem("logisense_refresh");
      localStorage.removeItem("logisense_user");
      setUser(null);
    }
  };

  const hasPermission = useCallback(
    (perm) => {
      if (!user) return false;
      if (user.is_superuser || user.role_code === "SUPER_ADMIN") return true;
      const perms = user.permissions || [];
      return perms.includes("*") || perms.includes(perm);
    },
    [user]
  );

  const hasAnyPermission = useCallback(
    (permList = []) => {
      if (!permList.length) return true;
      return permList.some((p) => hasPermission(p));
    },
    [hasPermission]
  );

  const hasRole = useCallback(
    (...roles) => {
      if (!user) return false;
      return roles.includes(user.role_code);
    },
    [user]
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: Boolean(user),
        login,
        registerCustomer,
        logout,
        refreshProfile,
        hasPermission,
        hasAnyPermission,
        hasRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
