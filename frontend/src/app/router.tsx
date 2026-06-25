import {
  createBrowserRouter,
  createMemoryRouter,
  Navigate,
  type RouteObject
} from "react-router-dom";

import { ProtectedRoute } from "../features/auth/components/ProtectedRoute";
import { PublicOnlyRoute } from "../features/auth/components/PublicOnlyRoute";
import { RouteLoading } from "../features/auth/components/RouteLoading";
import { useMeQuery } from "../features/auth/hooks";
import { FilesPage } from "../pages/FilesPage";
import { LoginPage } from "../pages/LoginPage";
import { RegisterPage } from "../pages/RegisterPage";

function RootRedirect() {
  const { data: user, isLoading } = useMeQuery();

  if (isLoading) {
    return <RouteLoading />;
  }

  return <Navigate replace to={user ? "/files" : "/login"} />;
}

export const appRoutes: RouteObject[] = [
  {
    path: "/",
    element: <RootRedirect />
  },
  {
    element: <PublicOnlyRoute />,
    children: [
      {
        path: "/login",
        element: <LoginPage />
      },
      {
        path: "/register",
        element: <RegisterPage />
      }
    ]
  },
  {
    element: <ProtectedRoute />,
    children: [
      {
        path: "/files",
        element: <FilesPage />
      }
    ]
  },
  {
    path: "*",
    element: <RootRedirect />
  }
];

export function createAppRouter() {
  return createBrowserRouter(appRoutes);
}

export function createTestRouter(initialEntries: string[]) {
  return createMemoryRouter(appRoutes, { initialEntries });
}
