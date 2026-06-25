import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { normalizeApiError } from "../../../shared/api/errors";
import { Alert } from "../../../shared/ui/Alert";
import { Button } from "../../../shared/ui/Button";
import { Input } from "../../../shared/ui/Input";
import { PasswordInput } from "../../../shared/ui/PasswordInput";
import { useLoginMutation } from "../hooks";
import { loginSchema, type LoginFormValues } from "../schemas";

type RedirectState = {
  from?: {
    pathname: string;
    search?: string;
  };
};

export function LoginForm() {
  const [serverError, setServerError] = useState<string | null>(null);
  const location = useLocation();
  const navigate = useNavigate();
  const loginMutation = useLoginMutation();
  const from = (location.state as RedirectState | null)?.from;
  const redirectTo = from ? `${from.pathname}${from.search ?? ""}` : "/files";
  const {
    formState: { errors },
    handleSubmit,
    register,
    setError
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: "",
      password: ""
    }
  });

  function applyError(error: unknown) {
    const apiError = normalizeApiError(error);
    const knownFields = new Set(["email", "password"]);
    let hasFieldError = false;

    for (const [field, message] of Object.entries(apiError.fieldErrors)) {
      if (knownFields.has(field)) {
        setError(field as keyof LoginFormValues, { message });
        hasFieldError = true;
      }
    }

    setServerError(hasFieldError ? null : apiError.message);
  }

  function onSubmit(values: LoginFormValues) {
    setServerError(null);
    loginMutation.mutate(values, {
      onSuccess: () => {
        navigate(redirectTo, { replace: true });
      },
      onError: applyError
    });
  }

  return (
    <form className="auth-form" onSubmit={handleSubmit(onSubmit)} noValidate>
      {serverError ? <Alert tone="error">{serverError}</Alert> : null}
      <Input
        autoComplete="email"
        error={errors.email?.message}
        label="Email"
        placeholder="you@example.com"
        type="email"
        {...register("email")}
      />
      <PasswordInput
        autoComplete="current-password"
        error={errors.password?.message}
        label="Password"
        placeholder="Enter your password"
        {...register("password")}
      />
      <Button isLoading={loginMutation.isPending} type="submit">
        Sign In
      </Button>
      <p className="auth-switch">
        Do not have an account? <Link to="/register">Register</Link>
      </p>
    </form>
  );
}
