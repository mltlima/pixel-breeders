import { RouterProvider } from "react-router-dom";

import { createAppRouter } from "./router";

const router = createAppRouter();

export function App() {
  return <RouterProvider future={{ v7_startTransition: true }} router={router} />;
}
