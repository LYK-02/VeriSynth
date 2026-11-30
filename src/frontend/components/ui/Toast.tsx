"use client";

import { useEffect } from "react";
import { CheckCircle2, X } from "lucide-react";

export interface ToastProps {
  message: string | null;
  actionLabel?: string;
  onAction?: () => void;
  onDismiss: () => void;
  durationMs?: number;
  aboveStickyBar?: boolean;
}

export function Toast({
  message,
  actionLabel,
  onAction,
  onDismiss,
  durationMs = 8000,
  aboveStickyBar = false,
}: ToastProps) {
  useEffect(() => {
    if (!message || durationMs <= 0) return undefined;
    const timer = window.setTimeout(onDismiss, durationMs);
    return () => window.clearTimeout(timer);
  }, [message, durationMs, onDismiss]);

  if (!message) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className={[
        "fixed left-1/2 z-50 flex w-[calc(100%-2rem)] max-w-md -translate-x-1/2 items-center justify-between gap-3 rounded-card border border-ink/20 bg-ink px-4 py-2.5 text-sm text-surface shadow-subtle transition-opacity duration-fast sm:w-auto sm:max-w-none",
        aboveStickyBar ? "bottom-24" : "bottom-6",
      ].join(" ")}
    >
      <CheckCircle2
        className="h-4 w-4 shrink-0 text-highlight"
        strokeWidth={1.5}
        aria-hidden="true"
      />
      <span>{message}</span>
      {actionLabel && onAction ? (
        <button
          type="button"
          onClick={onAction}
          className="min-h-[40px] rounded-button px-2 font-semibold text-highlight underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-highlight"
        >
          {actionLabel}
        </button>
      ) : null}
      <button
        type="button"
        onClick={onDismiss}
        aria-label="Dismiss notification"
        className="inline-flex min-h-[40px] min-w-[40px] items-center justify-center rounded-button text-surface/80 hover:text-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-highlight"
      >
        <X className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
      </button>
    </div>
  );
}
