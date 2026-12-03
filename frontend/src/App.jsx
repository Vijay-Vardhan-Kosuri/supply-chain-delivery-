import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./contexts/AuthContext";
import { ToastProvider } from "./contexts/ToastContext";
import AppShell from "./layouts/AppShell";
import { PermissionRoute, ProtectedRoute } from "./routes/ProtectedRoute";
import {
  ForgotPasswordPage,
  LoginPage,
  ProfilePage,
  RegisterPage,
  ResetPasswordPage,
  UnauthorizedPage,
} from "./pages/AuthPages";
import MasterDashboard from "./dashboards/RoleDashboards";
import { ShipmentsPage, ShipmentTrackingPage } from "./modules/ShipmentsModule";
import {
  DeliveryAgentsPage,
  DeliveryOperationsPage,
  FleetManagementPage,
  RouteManagementPage,
  WarehouseManagementPage,
} from "./modules/OperationsModules";
import {
  DelayPredictionPage,
  DeliveryTimePredictionPage,
  HighRiskZonesPage,
  PerformanceAnalyticsPage,
  RouteIntelligencePage,
} from "./modules/IntelligenceModules";
import {
  DataExplorationPage,
  DatasetManagementPage,
  ModelEvaluationPage,
  ModelTrainingPage,
  PredictionHistoryPage,
} from "./modules/DataScienceModules";
import {
  AuditLogsPage,
  NotificationsAlertsPage,
  OrganizationManagementPage,
  ReportsPage,
  RolePermissionsPage,
  SystemSettingsPage,
  UserManagementPage,
} from "./modules/ManagementModules";

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Public Auth Routes */}
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />

            {/* Protected Enterprise Application Shell */}
            <Route element={<ProtectedRoute />}>
              <Route element={<AppShell />}>
                <Route path="/" element={<Navigate to="/dashboard" replace />} />
                <Route path="/dashboard" element={<MasterDashboard />} />
                <Route path="/profile" element={<ProfilePage />} />
                <Route path="/notifications" element={<NotificationsAlertsPage />} />
                <Route path="/unauthorized" element={<UnauthorizedPage />} />

                {/* Logistics Operations */}
                <Route
                  path="/shipments"
                  element={
                    <PermissionRoute requiredPerms={["shipments.view"]}>
                      <ShipmentsPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/tracking"
                  element={
                    <PermissionRoute requiredPerms={["shipments.view"]}>
                      <ShipmentTrackingPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/deliveries"
                  element={
                    <PermissionRoute requiredPerms={["deliveries.view"]}>
                      <DeliveryOperationsPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/routes"
                  element={
                    <PermissionRoute requiredPerms={["routes.view"]}>
                      <RouteManagementPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/fleet"
                  element={
                    <PermissionRoute requiredPerms={["fleet.view"]}>
                      <FleetManagementPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/warehouses"
                  element={
                    <PermissionRoute requiredPerms={["warehouses.view"]}>
                      <WarehouseManagementPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/agents"
                  element={
                    <PermissionRoute requiredPerms={["agents.view"]}>
                      <DeliveryAgentsPage />
                    </PermissionRoute>
                  }
                />

                {/* Intelligence */}
                <Route
                  path="/intelligence/delivery-time"
                  element={
                    <PermissionRoute requiredPerms={["predictions.run"]}>
                      <DeliveryTimePredictionPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/intelligence/delay-risk"
                  element={
                    <PermissionRoute requiredPerms={["predictions.run"]}>
                      <DelayPredictionPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/intelligence/routes"
                  element={
                    <PermissionRoute requiredPerms={["intelligence.routes"]}>
                      <RouteIntelligencePage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/intelligence/high-risk-zones"
                  element={
                    <PermissionRoute requiredPerms={["intelligence.zones"]}>
                      <HighRiskZonesPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/intelligence/performance"
                  element={
                    <PermissionRoute requiredPerms={["analytics.view"]}>
                      <PerformanceAnalyticsPage />
                    </PermissionRoute>
                  }
                />

                {/* Data Science */}
                <Route
                  path="/data-science/datasets"
                  element={
                    <PermissionRoute requiredPerms={["datasets.view"]}>
                      <DatasetManagementPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/data-science/exploration"
                  element={
                    <PermissionRoute requiredPerms={["datasets.view"]}>
                      <DataExplorationPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/data-science/training"
                  element={
                    <PermissionRoute requiredPerms={["ml.view"]}>
                      <ModelTrainingPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/data-science/evaluation"
                  element={
                    <PermissionRoute requiredPerms={["ml.view"]}>
                      <ModelEvaluationPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/data-science/predictions"
                  element={
                    <PermissionRoute requiredPerms={["ml.view"]}>
                      <PredictionHistoryPage />
                    </PermissionRoute>
                  }
                />

                {/* Management */}
                <Route
                  path="/management/users"
                  element={
                    <PermissionRoute requiredPerms={["users.view"]}>
                      <UserManagementPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/management/roles"
                  element={
                    <PermissionRoute requiredPerms={["roles.view"]}>
                      <RolePermissionsPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/management/organizations"
                  element={
                    <PermissionRoute requiredPerms={["organizations.view"]}>
                      <OrganizationManagementPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/management/reports"
                  element={
                    <PermissionRoute requiredPerms={["reports.export"]}>
                      <ReportsPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/management/audit-logs"
                  element={
                    <PermissionRoute requiredPerms={["audit.view"]}>
                      <AuditLogsPage />
                    </PermissionRoute>
                  }
                />
                <Route
                  path="/management/settings"
                  element={
                    <PermissionRoute requiredPerms={["settings.manage"]}>
                      <SystemSettingsPage />
                    </PermissionRoute>
                  }
                />
              </Route>
            </Route>

            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  );
}
