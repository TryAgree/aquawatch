import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, Navigate, RouterProvider } from "react-router-dom";

// 字型（fixed weights，本地引入，不依賴 CDN）
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/jetbrains-mono/500.css";

// 全站樣式（內含 tokens.css import + Tailwind layers + reset）
import "@/styles/globals.css";

import { Dashboard } from "@/pages/Dashboard";
import { DesignSystemShowcase } from "@/pages/DesignSystemShowcase";
import { PondDetail } from "@/pages/PondDetail";

// react-router v7：createBrowserRouter + RouterProvider 為主推 API。
// 路由表 < 5 條 YAGNI，不抽單獨檔。
const router = createBrowserRouter([
  { path: "/", element: <Navigate to="/dashboard" replace /> },
  { path: "/dashboard", element: <Dashboard /> },
  { path: "/pond/:id", element: <PondDetail /> },
  { path: "/showcase", element: <DesignSystemShowcase /> },
  { path: "*", element: <Navigate to="/dashboard" replace /> },
]);

const rootElement = document.getElementById("root");
if (!rootElement) {
  throw new Error("Root element #root not found in index.html");
}

createRoot(rootElement).render(
  <StrictMode>
    <RouterProvider router={router} />
  </StrictMode>,
);
