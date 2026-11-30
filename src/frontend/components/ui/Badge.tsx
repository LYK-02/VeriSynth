import { AlertTriangle, CheckCircle2, CircleDot, XCircle } from "lucide-react";

export type BadgeVariant = "verified" | "weak" | "rejected" | "proposed";

export interface BadgeProps {
  variant: BadgeVariant;
  label?: string;
  className?: string;
}

const BADGE_CONFIG: Record<
  BadgeVariant,
  {
    defaultLabel: string;
    containerClasses: string;
    iconClasses: string;
    Icon: typeof CheckCircle2;
  }
> = {
  verified: {
    defaultLabel: "Verified",
    containerClasses: "bg-verified-tint text-ink border-verified/40",
    iconClasses: "text-verified",
    Icon: CheckCircle2,
  },
  weak: {
    defaultLabel: "Weak signal",
    containerClasses: "bg-weak-tint text-ink border-weak/50",
    iconClasses: "text-ink",
    Icon: AlertTriangle,
  },
  rejected: {
    defaultLabel: "Rejected",
    containerClasses: "bg-rejected-tint text-ink border-rejected/40",
    iconClasses: "text-rejected",
    Icon: XCircle,
  },
  proposed: {
    defaultLabel: "Proposed",
    containerClasses: "bg-paper text-ink border-rule",
    iconClasses: "text-muted",
    Icon: CircleDot,
  },
};

export function Badge({ variant, label, className = "" }: BadgeProps) {
  const { defaultLabel, containerClasses, iconClasses, Icon } = BADGE_CONFIG[variant];
  return (
    <span
      className={[
        "inline-flex items-center gap-1.5 rounded-button border px-2.5 py-0.5 text-xs font-medium",
        containerClasses,
        className,
      ].join(" ")}
    >
      <Icon
        className={["h-4 w-4 shrink-0", iconClasses].join(" ")}
        strokeWidth={1.5}
        aria-hidden="true"
      />
      <span>{label ?? defaultLabel}</span>
    </span>
  );
}
