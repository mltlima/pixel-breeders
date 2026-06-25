import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { normalizeApiError } from "../../../shared/api/errors";
import { Alert } from "../../../shared/ui/Alert";
import { Button } from "../../../shared/ui/Button";
import { Input } from "../../../shared/ui/Input";
import { PasswordInput } from "../../../shared/ui/PasswordInput";
import { useRegisterMutation } from "../hooks";
import { registerSchema, type RegisterFormValues } from "../schemas";

type RedirectState = {
  from?: {
    pathname: string;
    search?: string;
  };
};

export function RegisterForm() {
  const [serverError, setServerError] = useState<string | null>(null);
  const location = useLocation();
  const navigate = useNavigate();
  const registerMutation = useRegisterMutation();
  const from = (location.state as RedirectState | null)?.from;
  const redirectTo = from ? `${from.pathname}${from.search ?? ""}` : "/files";
  const {
    formState: { errors },
    handleSubmit,
    register,
    setError
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      email: "",
      password: "",
      confirmPassword: ""
    }
  });

  function applyError(error: unknown) {
    const apiError = normalizeApiError(error);
    const knownFields = new Set(["email", "password"]);
    let hasFieldError = false;

    for (const [field, message] of Object.entries(apiError.fieldErrors)) {
      if (knownFields.has(field)) {
        setError(field as keyof RegisterFormValues, { message });
        hasFieldError = true;
      }
    }

    setServerError(hasFieldError ? null : apiError.message);
  }

  function onSubmit(values: RegisterFormValues) {
    setServerError(null);
    registerMutation.mutate(
      {
        email: values.email,
        password: values.password
      },
      {
        onSuccess: () => {
          navigate(redirectTo, { replace: true });
        },
        onError: applyError
      }
    );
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
        autoComplete="new-password"
        error={errors.password?.message}
        label="Password"
        placeholder="Create a password"
        {...register("password")}
      />
      <PasswordInput
        autoComplete="new-password"
        error={errors.confirmPassword?.message}
        label="Confirm Password"
        placeholder="Confirm your password"
        {...register("confirmPassword")}
      />
      <Button isLoading={registerMutation.isPending} type="submit">
        Register
      </Button>
      <p className="auth-switch">
        Already have an account? <Link to="/login">Sign in</Link>
      </p>
    </form>
  );
}
