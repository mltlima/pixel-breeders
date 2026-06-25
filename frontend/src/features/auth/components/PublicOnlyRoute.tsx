import { Navigate, Outlet } from "react-router-dom";

import { useMeQuery } from "../hooks";
import { RouteLoading } from "./RouteLoading";

export function PublicOnlyRoute() {
  const { data: user, isLoading } = useMeQuery();

  if (isLoading) {
    return <RouteLoading />;
  }

  if (user) {
    return <Navigate replace to="/files" />;
  }

  return <Outlet />;
}
