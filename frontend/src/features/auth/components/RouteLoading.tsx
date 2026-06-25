import { Spinner } from "../../../shared/ui/Spinner";

export function RouteLoading() {
  return (
    <main className="loading-screen">
      <Spinner />
      <span>Loading your session...</span>
    </main>
  );
}
