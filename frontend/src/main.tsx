import React from "react";
import ReactDOM from "react-dom/client";
import { Provider } from "react-redux";
import { RouterProvider } from "react-router-dom";
import { store } from "./app/store";
import { router } from "./app/router";
import { ErrorBoundary } from "./components/ui/ErrorBoundary";
import { useThemeSync } from "./hooks/useThemeSync";
import "./styles/globals.css";

const AppBootstrap = () => {
  useThemeSync();
  return <RouterProvider router={router} />;
};

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <Provider store={store}>
      <ErrorBoundary>
        <AppBootstrap />
      </ErrorBoundary>
    </Provider>
  </React.StrictMode>,
);
