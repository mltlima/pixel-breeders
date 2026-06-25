import { Navigate, Outlet, useLocation } from "react-router-dom";

import { useMeQuery } from "../hooks";
import { RouteLoading } from "./RouteLoading";

export function ProtectedRoute() {
  const location = useLocation();
  const { data: user, isLoading } = useMeQuery();

  if (isLoading) {
    return <RouteLoading />;
  }

  if (!user) {
    return <Navigate replace state={{ from: location }} to="/login" />;
  }

  return <Outlet />;
}
