import type { ReactNode } from "react";
import { AlertTriangle, Info, XCircle } from "lucide-react";
import { Button } from "./Button";

export type BannerVariant = "info" | "warning" | "error";

export interface BannerProps {
  variant: BannerVariant;
  title?: string;
  children: ReactNode;
  actionLabel?: string;
  onAction?: () => void;
  actionDisabled?: boolean;
  className?: string;
}

const BANNER_CONFIG: Record<
  BannerVariant,
  { container: string; iconClass: string; Icon: typeof Info; role: "status" | "alert" }
> = {
  info: {
    container: "border-accent/30 bg-accent-tint text-ink",
    iconClass: "text-accent",
    Icon: Info,
    role: "status",
  },
  warning: {
    container: "border-weak/50 bg-weak-tint text-ink",
    iconClass: "text-ink",
    Icon: AlertTriangle,
    role: "status",
  },
  error: {
    container: "border-rejected/40 bg-rejected-tint text-ink",
    iconClass: "text-rejected",
    Icon: XCircle,
    role: "alert",
  },
};

export function Banner({
  variant,
  title,
  children,
  actionLabel,
  onAction,
  actionDisabled = false,
  className = "",
}: BannerProps) {
  const { container, iconClass, Icon, role } = BANNER_CONFIG[variant];

  return (
    <div
      role={role}
      aria-live={variant === "error" ? "assertive" : "polite"}
      className={[
        "flex flex-col gap-3 rounded-card border p-4 sm:flex-row sm:items-center sm:justify-between",
        container,
        className,
      ].join(" ")}
    >
      <div className="flex items-start gap-3">
        <Icon
          className={["mt-0.5 h-4 w-4 shrink-0", iconClass].join(" ")}
          strokeWidth={1.5}
          aria-hidden="true"
        />
        <div className="text-sm">
          {title ? <p className="font-semibold text-ink">{title}</p> : null}
          <div className="text-ink">{children}</div>
        </div>
      </div>
      {actionLabel && onAction ? (
        <Button
          variant={variant === "error" ? "danger-outline" : "secondary"}
          onClick={onAction}
          disabled={actionDisabled}
          className="shrink-0"
        >
          {actionLabel}
        </Button>
      ) : null}
    </div>
  );
}
