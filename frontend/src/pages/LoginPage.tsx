import { zodResolver } from "@hookform/resolvers/zod";
import { Lock } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";
import { z } from "zod";
import { useAppContext } from "../context/AppContext";
import { apiClient, extractApiErrorMessage } from "../services/api";
import type { ApiEnvelope, LoginResponseData } from "../types/api";

const loginSchema = z.object({
  identifier: z.string().min(2, "Enter your username or email."),
  password: z.string().min(6, "Password must be at least 6 characters."),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export function LoginPage() {
  const { t, setStaffSession } = useAppContext();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      const res = await apiClient.post<ApiEnvelope<LoginResponseData>>("/auth/login", values);
      const data = res.data.data;
      setStaffSession(data.user, data.access_token, data.csrf_token);
      if (data.user.role === "triage_nurse") {
        navigate("/nurse", { replace: true });
      } else if (data.user.role === "doctor") {
        navigate("/doctor", { replace: true });
      } else if (data.user.role === "admin") {
        navigate("/admin", { replace: true });
      } else {
        navigate("/reception", { replace: true });
      }
    } catch (err) {
      setServerError(extractApiErrorMessage(err, "Sign in failed."));
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-12">
      <div className="rounded-2xl border border-slate-200 bg-white p-7 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-navy-800 text-white">
            <Lock className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-navy-900">{t.auth.title}</h1>
            <p className="text-xs text-slate-600">{t.auth.subtitle}</p>
          </div>
        </div>

        {serverError && (
          <div
            role="alert"
            className="mt-4 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-800"
          >
            {serverError}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="mt-5 space-y-4" noValidate>
          <div>
            <label htmlFor="identifier" className="block text-sm font-medium text-slate-800">
              {t.auth.identifierLabel}
            </label>
            <input
              id="identifier"
              type="text"
              autoComplete="username"
              aria-invalid={errors.identifier ? "true" : "false"}
              aria-describedby={errors.identifier ? "identifier-error" : undefined}
              {...register("identifier")}
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-700"
            />
            {errors.identifier && (
              <p id="identifier-error" className="mt-1 text-xs text-red-700">
                {errors.identifier.message}
              </p>
            )}
          </div>

          <div>
            <label htmlFor="password" className="block text-sm font-medium text-slate-800">
              {t.auth.passwordLabel}
            </label>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              aria-invalid={errors.password ? "true" : "false"}
              aria-describedby={errors.password ? "password-error" : undefined}
              {...register("password")}
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-700"
            />
            {errors.password && (
              <p id="password-error" className="mt-1 text-xs text-red-700">
                {errors.password.message}
              </p>
            )}
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full min-h-[44px] rounded-lg bg-navy-800 px-4 py-2.5 text-sm font-semibold text-white hover:bg-navy-900 disabled:opacity-60"
          >
            {isSubmitting ? t.auth.signingIn : t.auth.signInButton}
          </button>
        </form>
      </div>
    </div>
  );
}
