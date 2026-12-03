import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowRight, KeyRound, Lock, Mail, ShieldAlert, Truck, User } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import api, { extractApiError } from "../services/api";

const DEMO_ACCOUNTS = [
  { role: "Super Admin", email: "superadmin@logisense.io", pw: "LogiSense@Admin2026!" },
  { role: "Operations Manager", email: "ops.manager@logisense.io", pw: "LogiSense@Demo2026!" },
  { role: "Fleet Manager", email: "fleet.manager@logisense.io", pw: "LogiSense@Demo2026!" },
  { role: "Warehouse Manager", email: "warehouse.manager@logisense.io", pw: "LogiSense@Demo2026!" },
  { role: "Delivery Agent", email: "agent.one@logisense.io", pw: "LogiSense@Demo2026!" },
  { role: "Data Analyst", email: "data.analyst@logisense.io", pw: "LogiSense@Demo2026!" },
  { role: "Customer", email: "customer@logisense.io", pw: "LogiSense@Demo2026!" },
];

function AuthShell({ title, subtitle, children }) {
  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Left Enterprise Logistics Brand Panel (pure CSS geometric & typography, zero AI images) */}
      <div className="hidden lg:flex lg:w-[46%] bg-ink-950 text-white p-12 flex-col justify-between relative overflow-hidden">
        <div
          className="absolute inset-0 opacity-20"
          style={{
            backgroundImage:
              "radial-gradient(circle at 20% 25%, #dc2626 0%, transparent 45%), radial-gradient(circle at 80% 80%, #1e293b 0%, transparent 50%)",
          }}
        />
        <div
          className="absolute inset-0 opacity-10"
          style={{
            backgroundImage: "linear-gradient(to right, #334155 1px, transparent 1px), linear-gradient(to bottom, #334155 1px, transparent 1px)",
            backgroundSize: "40px 40px",
          }}
        />
        <div className="relative z-10 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-red-600 flex items-center justify-center shadow-lg shadow-red-900/40">
            <Truck className="w-5 h-5 text-white" />
          </div>
          <div>
            <span className="text-lg font-extrabold tracking-tight">
              LOGI<span className="text-red-500">SENSE</span>
            </span>
            <p className="text-[10px] uppercase tracking-[0.22em] text-slate-400">Intelligence Platform</p>
          </div>
        </div>

        <div className="relative z-10 max-w-md space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-red-600/15 border border-red-500/30 text-red-400 text-xs font-semibold">
            Supply Chain & Delivery Optimization
          </div>
          <h1 className="text-4xl font-extrabold tracking-tight leading-tight">
            Predictive Logistics Command &amp; Route Intelligence.
          </h1>
          <p className="text-slate-300 text-sm leading-relaxed">
            Real-time shipment lifecycle orchestration, calibrated ML delivery time &amp; delay prediction, geospatial corridor optimization, and enterprise RBAC governance.
          </p>
          <div className="grid grid-cols-3 gap-4 pt-4 border-t border-slate-800">
            <div>
              <div className="text-xl font-bold font-mono text-white">7 Roles</div>
              <div className="text-xs text-slate-400 mt-0.5">Hierarchical RBAC</div>
            </div>
            <div>
              <div className="text-xl font-bold font-mono text-white">4 ML Models</div>
              <div className="text-xs text-slate-400 mt-0.5">Time, Delay &amp; Zones</div>
            </div>
            <div>
              <div className="text-xl font-bold font-mono text-white">End-to-End</div>
              <div className="text-xs text-slate-400 mt-0.5">Audit &amp; Telemetry</div>
            </div>
          </div>
        </div>

        <div className="relative z-10 text-xs text-slate-500">
          &copy; {new Date().getFullYear()} LogiSense Intelligence &bull; Enterprise Logistics Operations
        </div>
      </div>

      {/* Right Auth Form Panel */}
      <div className="flex-1 flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md">
          <div className="lg:hidden flex items-center gap-2.5 mb-8">
            <div className="w-9 h-9 rounded-lg bg-red-600 flex items-center justify-center">
              <Truck className="w-5 h-5 text-white" />
            </div>
            <span className="text-lg font-extrabold tracking-tight text-slate-900">
              LOGI<span className="text-red-600">SENSE</span>
            </span>
          </div>
          <h2 className="text-2xl font-bold text-slate-900">{title}</h2>
          <p className="text-sm text-slate-500 mt-1 mb-6">{subtitle}</p>
          {children}
        </div>
      </div>
    </div>
  );
}

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});

export function LoginPage() {
  const { login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (values) => {
    setSubmitting(true);
    try {
      await login(values.email, values.password);
      toast.success("Authenticated successfully.");
      navigate("/dashboard");
    } catch (err) {
      toast.error(extractApiError(err, "Sign in failed."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell title="Sign in to LogiSense" subtitle="Access your role-authorized logistics control center">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1.5">Corporate / Account Email</label>
          <div className="relative">
            <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              {...register("email")}
              type="email"
              placeholder="name@logisense.io"
              className="w-full pl-10 pr-3.5 py-2.5 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-500/20 focus:border-red-600"
            />
          </div>
          {errors.email && <p className="text-xs text-red-600 mt-1">{errors.email.message}</p>}
        </div>

        <div>
          <div className="flex items-center justify-between mb-1.5">
            <label className="block text-xs font-semibold text-slate-700">Password</label>
            <Link to="/forgot-password" className="text-xs font-semibold text-red-600 hover:text-red-700">
              Forgot password?
            </Link>
          </div>
          <div className="relative">
            <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              {...register("password")}
              type="password"
              placeholder="Enter password"
              className="w-full pl-10 pr-3.5 py-2.5 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-500/20 focus:border-red-600"
            />
          </div>
          {errors.password && <p className="text-xs text-red-600 mt-1">{errors.password.message}</p>}
        </div>

        <button
          disabled={submitting}
          type="submit"
          className="w-full py-2.5 px-4 bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white text-sm font-semibold rounded-lg shadow-sm flex items-center justify-center gap-2 transition-colors"
        >
          {submitting ? "Signing in..." : "Sign In"}
          <ArrowRight className="w-4 h-4" />
        </button>
      </form>

      <p className="text-xs text-center text-slate-600 mt-5">
        New Customer / Shipper?{" "}
        <Link to="/register" className="font-semibold text-red-600 hover:underline">
          Create a Customer Account
        </Link>
      </p>

      {/* Development-Only Demo Quick Switcher */}
      <div className="mt-7 p-4 bg-white border border-slate-200 rounded-xl">
        <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-2.5">
          Development Demo Accounts (Click to Fill)
        </p>
        <div className="grid grid-cols-2 gap-1.5">
          {DEMO_ACCOUNTS.map((acc) => (
            <button
              key={acc.email}
              type="button"
              onClick={() => {
                setValue("email", acc.email);
                setValue("password", acc.pw);
              }}
              className="text-left px-2.5 py-1.5 rounded-md border border-slate-200 hover:border-red-300 hover:bg-red-50/50 transition-colors"
            >
              <div className="text-[11px] font-semibold text-slate-800">{acc.role}</div>
              <div className="text-[10px] font-mono text-slate-500 truncate">{acc.email}</div>
            </button>
          ))}
        </div>
      </div>
    </AuthShell>
  );
}

const registerSchema = z
  .object({
    full_name: z.string().min(2, "Full name is required"),
    email: z.string().email("Valid email required"),
    phone: z.string().optional(),
    company_name: z.string().optional(),
    password: z.string().min(8, "Minimum 8 characters required"),
    confirm_password: z.string(),
  })
  .refine((d) => d.password === d.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  });

export function RegisterPage() {
  const { registerCustomer } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (values) => {
    setSubmitting(true);
    try {
      await registerCustomer(values);
      toast.success("Customer account created successfully.");
      navigate("/dashboard");
    } catch (err) {
      toast.error(extractApiError(err, "Registration failed."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell title="Create Customer Account" subtitle="Self-service registration for shippers & enterprise clients">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-3.5">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
          <input
            {...register("full_name")}
            className="w-full px-3.5 py-2 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:border-red-600"
            placeholder="Priya Deshmukh"
          />
          {errors.full_name && <p className="text-xs text-red-600 mt-1">{errors.full_name.message}</p>}
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Email</label>
            <input
              {...register("email")}
              type="email"
              className="w-full px-3.5 py-2 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:border-red-600"
              placeholder="client@company.com"
            />
            {errors.email && <p className="text-xs text-red-600 mt-1">{errors.email.message}</p>}
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Phone</label>
            <input
              {...register("phone")}
              className="w-full px-3.5 py-2 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:border-red-600"
              placeholder="+91-98..."
            />
          </div>
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Company Name (Optional)</label>
          <input
            {...register("company_name")}
            className="w-full px-3.5 py-2 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:border-red-600"
            placeholder="Acme Retail Pvt Ltd"
          />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
            <input
              {...register("password")}
              type="password"
              className="w-full px-3.5 py-2 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:border-red-600"
            />
            {errors.password && <p className="text-xs text-red-600 mt-1">{errors.password.message}</p>}
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Confirm Password</label>
            <input
              {...register("confirm_password")}
              type="password"
              className="w-full px-3.5 py-2 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:border-red-600"
            />
            {errors.confirm_password && <p className="text-xs text-red-600 mt-1">{errors.confirm_password.message}</p>}
          </div>
        </div>
        <button
          disabled={submitting}
          type="submit"
          className="w-full py-2.5 bg-red-600 hover:bg-red-700 text-white text-sm font-semibold rounded-lg"
        >
          {submitting ? "Creating account..." : "Register Customer Account"}
        </button>
      </form>
      <p className="text-xs text-center text-slate-600 mt-5">
        Already registered?{" "}
        <Link to="/login" className="font-semibold text-red-600 hover:underline">
          Sign in
        </Link>
      </p>
    </AuthShell>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [devToken, setDevToken] = useState("");
  const toast = useToast();

  const submit = async (e) => {
    e.preventDefault();
    try {
      const res = await api.post("/accounts/auth/forgot-password/", { email });
      toast.success(res.data.detail);
      if (res.data.dev_reset_token) setDevToken(res.data.dev_reset_token);
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  return (
    <AuthShell title="Reset Password" subtitle="Request a secure password reset token">
      <form onSubmit={submit} className="space-y-4">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Account Email</label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full px-3.5 py-2.5 text-sm bg-white border border-slate-300 rounded-lg"
            placeholder="user@logisense.io"
          />
        </div>
        <button type="submit" className="w-full py-2.5 bg-red-600 hover:bg-red-700 text-white text-sm font-semibold rounded-lg">
          Request Reset Token
        </button>
      </form>
      {devToken && (
        <div className="mt-4 p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-900">
          <p className="font-semibold">Development Reset Token Generated:</p>
          <p className="font-mono break-all mt-1">{devToken}</p>
          <Link to={`/reset-password?token=${devToken}`} className="inline-block mt-2 font-semibold text-red-700 underline">
            Proceed to Reset Password &rarr;
          </Link>
        </div>
      )}
      <p className="text-xs text-center mt-5">
        <Link to="/login" className="text-red-600 font-semibold hover:underline">
          Back to Sign In
        </Link>
      </p>
    </AuthShell>
  );
}

export function ResetPasswordPage() {
  const params = new URLSearchParams(window.location.search);
  const [token, setToken] = useState(params.get("token") || "");
  const [newPassword, setNewPassword] = useState("");
  const toast = useToast();
  const navigate = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    try {
      await api.post("/accounts/auth/reset-password/", { token, new_password: newPassword });
      toast.success("Password updated. Please sign in.");
      navigate("/login");
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  return (
    <AuthShell title="Set New Password" subtitle="Enter your reset token and new password">
      <form onSubmit={submit} className="space-y-4">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Reset Token</label>
          <input
            required
            value={token}
            onChange={(e) => setToken(e.target.value)}
            className="w-full px-3.5 py-2.5 text-sm font-mono bg-white border border-slate-300 rounded-lg"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">New Password</label>
          <input
            type="password"
            required
            minLength={8}
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            className="w-full px-3.5 py-2.5 text-sm bg-white border border-slate-300 rounded-lg"
          />
        </div>
        <button type="submit" className="w-full py-2.5 bg-red-600 hover:bg-red-700 text-white text-sm font-semibold rounded-lg">
          Reset Password
        </button>
      </form>
    </AuthShell>
  );
}

export function UnauthorizedPage() {
  return (
    <div className="min-h-[60vh] flex flex-col items-center justify-center text-center p-6">
      <div className="w-14 h-14 rounded-2xl bg-red-50 border border-red-200 text-red-600 flex items-center justify-center mb-4">
        <ShieldAlert className="w-7 h-7" />
      </div>
      <h1 className="text-2xl font-bold text-slate-900">Access Restricted (403)</h1>
      <p className="text-sm text-slate-500 mt-2 max-w-md">
        Your current role permissions do not authorize access to this module. Contact your Super Admin if you need elevated privileges.
      </p>
      <Link to="/dashboard" className="mt-5 px-4 py-2 bg-slate-900 text-white text-sm font-semibold rounded-lg hover:bg-slate-800">
        Return to My Dashboard
      </Link>
    </div>
  );
}

export function ProfilePage() {
  const { user, refreshProfile } = useAuth();
  const toast = useToast();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [phone, setPhone] = useState(user?.phone || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");

  const updateProfile = async (e) => {
    e.preventDefault();
    try {
      await api.patch("/accounts/auth/me/", { full_name: fullName, phone });
      await refreshProfile();
      toast.success("Profile updated.");
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const changePassword = async (e) => {
    e.preventDefault();
    try {
      await api.post("/accounts/auth/change-password/", { current_password: currentPassword, new_password: newPassword });
      setCurrentPassword("");
      setNewPassword("");
      toast.success("Password changed successfully.");
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Account Profile &amp; Security</h1>
        <p className="text-sm text-slate-500">Manage your identity details and authentication credentials</p>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <form onSubmit={updateProfile} className="bg-white border border-slate-200 rounded-xl p-5 space-y-4">
          <div className="flex items-center gap-2 font-bold text-slate-900 text-sm">
            <User className="w-4 h-4 text-red-600" /> Profile Information
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Email (Read-Only)</label>
            <input disabled value={user?.email || ""} className="w-full px-3 py-2 text-sm bg-slate-100 border border-slate-200 rounded-lg text-slate-500" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Role</label>
            <input disabled value={user?.role_name || ""} className="w-full px-3 py-2 text-sm bg-slate-100 border border-slate-200 rounded-lg text-slate-500" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Full Name</label>
            <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Phone</label>
            <input value={phone} onChange={(e) => setPhone(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
          </div>
          <button type="submit" className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white text-xs font-semibold rounded-lg">
            Save Changes
          </button>
        </form>

        <form onSubmit={changePassword} className="bg-white border border-slate-200 rounded-xl p-5 space-y-4">
          <div className="flex items-center gap-2 font-bold text-slate-900 text-sm">
            <KeyRound className="w-4 h-4 text-red-600" /> Change Password
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Current Password</label>
            <input type="password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">New Password (min 8 chars)</label>
            <input type="password" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg" />
          </div>
          <button type="submit" className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold rounded-lg">
            Update Password
          </button>
        </form>
      </div>
    </div>
  );
}
