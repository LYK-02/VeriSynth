import { CheckCircle2, Circle, Loader2, XCircle } from "lucide-react";

export type StepState = "waiting" | "running" | "done" | "failed";

export interface StepItem {
  id: string;
  label: string;
  state: StepState;
  detail?: string;
}

export interface StepperProps {
  steps: StepItem[];
  className?: string;
}

const STATE_LABEL: Record<StepState, string> = {
  waiting: "Waiting",
  running: "Running",
  done: "Done",
  failed: "Failed",
};

export function Stepper({ steps, className = "" }: StepperProps) {
  const active =
    steps.find((s) => s.state === "running") ?? steps.find((s) => s.state === "failed");

  return (
    <div className={className}>
      <p className="sr-only" aria-live="polite">
        {active ? `Current stage: ${active.label} (${STATE_LABEL[active.state]})` : ""}
      </p>
      <ol className="space-y-3" aria-label="Pipeline progress">
        {steps.map((step, idx) => {
          const isDone = step.state === "done";
          const isRunning = step.state === "running";
          const isFailed = step.state === "failed";

          return (
            <li
              key={step.id}
              aria-current={isRunning ? "step" : undefined}
              className={[
                "flex items-center justify-between gap-3 rounded-card border px-4 py-3",
                isRunning
                  ? "border-accent bg-accent-tint"
                  : isFailed
                    ? "border-rejected/50 bg-rejected-tint"
                    : "border-rule bg-surface",
              ].join(" ")}
            >
              <div className="flex items-center gap-3">
                {isDone ? (
                  <CheckCircle2
                    className="h-4 w-4 shrink-0 text-verified"
                    strokeWidth={1.5}
                    aria-hidden="true"
                  />
                ) : isRunning ? (
                  <Loader2
                    className="h-4 w-4 shrink-0 animate-spin text-accent"
                    strokeWidth={1.5}
                    aria-hidden="true"
                  />
                ) : isFailed ? (
                  <XCircle
                    className="h-4 w-4 shrink-0 text-rejected"
                    strokeWidth={1.5}
                    aria-hidden="true"
                  />
                ) : (
                  <Circle
                    className="h-4 w-4 shrink-0 text-muted"
                    strokeWidth={1.5}
                    aria-hidden="true"
                  />
                )}
                <div>
                  <p className="text-sm font-medium text-ink">
                    <span className="mr-1.5 font-mono text-xs text-muted">{idx + 1}.</span>
                    {step.label}
                  </p>
                  {step.detail ? <p className="text-xs text-muted">{step.detail}</p> : null}
                </div>
              </div>
              <span
                className={[
                  "font-mono text-xs font-medium",
                  isDone
                    ? "text-verified"
                    : isRunning
                      ? "text-accent"
                      : isFailed
                        ? "text-rejected"
                        : "text-muted",
                ].join(" ")}
              >
                {STATE_LABEL[step.state]}
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
