import type { HTMLAttributes, ReactNode } from "react";

export interface CardProps extends HTMLAttributes<HTMLElement> {
  children: ReactNode;
  as?: "section" | "div" | "article";
}

export function Card({ children, as: Tag = "section", className = "", ...rest }: CardProps) {
  return (
    <Tag
      className={["rounded-card border border-rule bg-surface p-6 shadow-subtle", className].join(
        " ",
      )}
      {...rest}
    >
      {children}
    </Tag>
  );
}
