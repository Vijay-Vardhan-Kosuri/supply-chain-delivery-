import { useAuth } from "../contexts/AuthContext";
export function useRoleGuard(requiredPerms = []) {
  const { hasAnyPermission, user } = useAuth();
  return { allowed: hasAnyPermission(requiredPerms), roleCode: user?.role_code || "CUSTOMER" };
}
