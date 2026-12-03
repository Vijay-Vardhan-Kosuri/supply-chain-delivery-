import React from "react";
import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import { LoadingState } from "../components/UI";

export function ProtectedRoute() {
  const { isAuthenticated, loading } = useAuth();
  if (loading) return <LoadingState label="Verifying authentication session..." />;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <Outlet />;
}

export function PermissionRoute({ requiredPerms = [], children }) {
  const { isAuthenticated, loading, hasAnyPermission } = useAuth();
  if (loading) return <LoadingState />;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  if (requiredPerms.length > 0 && !hasAnyPermission(requiredPerms)) {
    return <Navigate to="/unauthorized" replace />;
  }
  return children || <Outlet />;
}
