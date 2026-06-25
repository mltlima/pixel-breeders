import { ShieldCheck } from "lucide-react";
import type { ReactNode } from "react";

import { BrandLogo } from "../../../shared/ui/BrandLogo";

type AuthCardProps = {
  children: ReactNode;
  subtitle: string;
  title: string;
};

export function AuthCard({ children, subtitle, title }: AuthCardProps) {
  return (
    <main className="auth-page">
      <section className="auth-card" aria-label={title}>
        <div className="auth-brand-panel">
          <BrandLogo />
          <div className="auth-illustration" aria-hidden="true">
            <div className="file-stack">
              <span />
              <span />
              <span />
            </div>
            <div className="shield-badge">
              <ShieldCheck size={30} />
            </div>
          </div>
          <div>
            <h2>Secure. Simple. Private.</h2>
            <p>Your files, always in your control.</p>
          </div>
        </div>
        <div className="auth-form-panel">
          <div className="auth-heading">
            <h1>{title}</h1>
            <p>{subtitle}</p>
          </div>
          {children}
        </div>
      </section>
    </main>
  );
}
