import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import {
  createBrowserRouter,
  Navigate,
  Outlet,
  RouterProvider,
} from "react-router-dom";
import { Toaster } from "sonner";

// 字型（fixed weights，本地引入，不依賴 CDN）
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/jetbrains-mono/500.css";

// 全站樣式（內含 tokens.css import + Tailwind layers + reset）
import "@/styles/globals.css";

import { AppShell } from "@/components/layout/AppShell";
import { AlertsPage } from "@/pages/AlertsPage";
import { Dashboard } from "@/pages/Dashboard";
import { DesignSystemShowcase } from "@/pages/DesignSystemShowcase";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { PondDetail } from "@/pages/PondDetail";

const router = createBrowserRouter([
  {
    element: (
      <AppShell>
        <Outlet />
      </AppShell>
    ),
    children: [
      { path: "/", element: <Navigate to="/dashboard" replace /> },
      { path: "/dashboard", element: <Dashboard /> },
      { path: "/pond/:id", element: <PondDetail /> },
      { path: "/alerts", element: <AlertsPage /> },
      { path: "/showcase", element: <DesignSystemShowcase /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
]);

const rootElement = document.getElementById("root");
if (!rootElement) {
  throw new Error("Root element #root not found in index.html");
}

createRoot(rootElement).render(
  <StrictMode>
    <RouterProvider router={router} />
    <Toaster
      theme="dark"
      position="top-right"
      richColors
      closeButton
      toastOptions={{
        classNames: {
          toast: "font-mono !bg-bg-overlay !border-border-default",
          title: "text-text-primary text-sm",
          description: "text-text-secondary text-xs",
        },
      }}
    />
  </StrictMode>,
);
