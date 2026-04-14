import { Suspense, lazy } from "react";
import { Navigate, createBrowserRouter } from "react-router-dom";
import { AppShell } from "../components/layout/AppShell";

const ChatPage = lazy(() => import("../features/chat/ChatPage"));

const RouteSkeleton = () => (
  <div className="flex min-h-screen flex-1 items-center justify-center bg-bg">
    <div className="flex flex-col items-center gap-3">
      <div className="h-8 w-8 animate-pulse rounded-xl bg-bg-elevated" />
      <p className="text-sm text-muted">Loading workspace…</p>
    </div>
  </div>
);

export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppShell />,
    children: [
      {
        index: true,
        element: (
          <Suspense fallback={<RouteSkeleton />}>
            <ChatPage />
          </Suspense>
        ),
      },
      { path: "*", element: <Navigate to="/" replace /> },
    ],
  },
]);
