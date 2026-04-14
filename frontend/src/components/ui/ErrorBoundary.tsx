import { Component, type ReactNode } from "react";

type Props = { children: ReactNode };
type State = { hasError: boolean };

export class ErrorBoundary extends Component<Props, State> {
  public state: State = { hasError: false };

  public static getDerivedStateFromError() {
    return { hasError: true };
  }

  public componentDidCatch(error: unknown) {
    // Keep logging centralized for future telemetry integration.
    console.error("Unhandled UI error:", error);
  }

  public render() {
    if (this.state.hasError) {
      return (
        <div className="mx-auto mt-20 max-w-xl rounded-2xl border border-border bg-bg-elevated p-8 text-center shadow-composer">
          <h1 className="text-xl font-semibold">Something went wrong</h1>
          <p className="mt-2 text-sm text-muted">Refresh the page to recover the session.</p>
        </div>
      );
    }
    return this.props.children;
  }
}
