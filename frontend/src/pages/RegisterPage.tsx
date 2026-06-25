import { AuthCard } from "../features/auth/components/AuthCard";
import { RegisterForm } from "../features/auth/components/RegisterForm";

export function RegisterPage() {
  return (
    <AuthCard subtitle="Join Pixel Breeders File Manager" title="Create your account">
      <RegisterForm />
    </AuthCard>
  );
}
