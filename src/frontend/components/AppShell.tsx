"use client";

import { useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ShieldCheck } from "lucide-react";
import { COPY } from "@/lib/copy";
import { ResponsibleAiModal } from "./ResponsibleAiModal";

export interface AppShellProps {
  children: ReactNode;
  headerAction?: ReactNode;
  wide?: boolean;
}

export function AppShell({ children, headerAction, wide = false }: AppShellProps) {
  const pathname = usePathname();
  const [aiModalOpen, setAiModalOpen] = useState(false);
  const showNewRunNav = pathname !== "/new" && !pathname.startsWith("/runs/");
  const containerWidthClass = wide ? "max-w-[1440px]" : "max-w-content";

  return (
    <div className="flex min-h-screen flex-col bg-paper text-ink">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-button focus:bg-accent focus:px-4 focus:py-2 focus:text-sm focus:text-surface"
      >
        Skip to content
      </a>

      <header className="border-b border-rule bg-surface print:hidden">
        <div
          className={[
            "mx-auto flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6",
            containerWidthClass,
          ].join(" ")}
        >
          <div className="flex flex-wrap items-center gap-3">
            <Link
              href="/"
              className="rounded-button font-serif text-2xl font-bold tracking-tight text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
            >
              {COPY.brand.wordmark}
            </Link>
            <span className="inline-flex items-center gap-1.5 rounded-button border border-verified/40 bg-verified-tint px-2.5 py-0.5 font-mono text-xs font-medium text-ink">
              <ShieldCheck
                className="h-4 w-4 shrink-0 text-verified"
                strokeWidth={1.5}
                aria-hidden="true"
              />
              {COPY.brand.freeModelsBadge}
            </span>
          </div>

          <div className="flex items-center gap-3">
            {headerAction}
            {showNewRunNav ? (
              <Link
                href="/new"
                className="inline-flex min-h-[40px] items-center rounded-button px-3 text-sm font-medium text-accent underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
              >
                {COPY.home.ctaNew}
              </Link>
            ) : null}
          </div>
        </div>
      </header>

      <main
        id="main-content"
        className={[
          "mx-auto w-full flex-1 px-4 py-8 sm:px-6 print:max-w-none print:px-0 print:py-0",
          containerWidthClass,
        ].join(" ")}
      >
        {children}
      </main>

      <footer className="border-t border-rule bg-surface print:hidden">
        <div
          className={[
            "mx-auto flex flex-wrap items-center justify-between gap-4 px-4 py-4 text-sm text-muted sm:px-6",
            containerWidthClass,
          ].join(" ")}
        >
          <p>{COPY.brand.tagline}</p>
          <div className="flex items-center gap-4">
            <button
              type="button"
              onClick={() => setAiModalOpen(true)}
              className="min-h-[40px] rounded-button px-2 font-medium text-accent underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
            >
              {COPY.brand.responsibleAiLink}
            </button>
            <a
              href={COPY.brand.repoUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex min-h-[40px] items-center rounded-button px-2 font-medium text-accent underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
            >
              {COPY.brand.repoLink}
            </a>
          </div>
        </div>
      </footer>

      <ResponsibleAiModal open={aiModalOpen} onClose={() => setAiModalOpen(false)} />
    </div>
  );
}
