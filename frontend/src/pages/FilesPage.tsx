import { useMeQuery } from "../features/auth/hooks";
import { LogoutButton } from "../features/auth/components/LogoutButton";
import { FileDashboard } from "../features/files/components/FileDashboard";
import { BrandLogo } from "../shared/ui/BrandLogo";

export function FilesPage() {
  const { data: user } = useMeQuery();

  return (
    <main className="app-shell">
      <header className="app-header">
        <BrandLogo className="app-brand" />
        <div className="app-actions">
          <div className="user-chip" aria-label={`Signed in as ${user?.email ?? "user"}`}>
            <span>{user?.email.charAt(0).toUpperCase() ?? "U"}</span>
            <strong>{user?.email}</strong>
          </div>
          <LogoutButton />
        </div>
      </header>
      <section className="files-hero">
        <div>
          <h1>My Files</h1>
          <p>Manage and access your files securely.</p>
        </div>
      </section>
      <section className="files-content">
        <FileDashboard />
      </section>
    </main>
  );
}
