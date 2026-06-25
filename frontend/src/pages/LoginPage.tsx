import { AuthCard } from "../features/auth/components/AuthCard";
import { LoginForm } from "../features/auth/components/LoginForm";

export function LoginPage() {
  return (
    <AuthCard subtitle="Sign in to your account" title="Welcome back">
      <LoginForm />
    </AuthCard>
  );
}
