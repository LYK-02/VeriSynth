import type { ButtonHTMLAttributes, ReactNode } from "react";

export type ButtonVariant = "primary" | "secondary" | "danger-outline" | "approve-outline";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  children: ReactNode;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary: "bg-accent text-surface border border-accent hover:opacity-95 disabled:opacity-50",
  secondary: "bg-surface text-accent border border-accent hover:bg-accent-tint disabled:opacity-50",
  "danger-outline":
    "bg-surface text-rejected border border-rejected hover:bg-rejected-tint disabled:opacity-50",
  "approve-outline":
    "bg-surface text-verified border border-verified hover:bg-verified-tint disabled:opacity-50",
};

export function getButtonClasses(variant: ButtonVariant = "primary", className = ""): string {
  return [
    "inline-flex min-h-[40px] items-center justify-center gap-2 rounded-button px-4 py-2 text-sm font-medium",
    "transition-[color,background-color,border-color,opacity,transform] duration-fast cursor-pointer active:scale-[0.99] disabled:cursor-not-allowed disabled:active:scale-100",
    "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-paper",
    VARIANT_CLASSES[variant],
    className,
  ].join(" ");
}

export function Button({
  variant = "primary",
  className = "",
  type = "button",
  children,
  ...rest
}: ButtonProps) {
  return (
    <button type={type} className={getButtonClasses(variant, className)} {...rest}>
      {children}
    </button>
  );
}
