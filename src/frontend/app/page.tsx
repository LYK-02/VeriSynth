"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CheckCircle2, Clock, FileSearch, FileText, Lock, ShieldCheck } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ResponsibleAiModal } from "@/components/ResponsibleAiModal";
import { ReviewSpecimen } from "@/components/home/ReviewSpecimen";
import { Banner, Button, Card, getButtonClasses } from "@/components/ui";
import { ApiClientError, startBenchmarkDemo } from "@/lib/api";
import { COPY } from "@/lib/copy";
import { useColdStartNotice } from "@/lib/useColdStartNotice";

const STEP_ICONS = [ShieldCheck, FileText, FileSearch, CheckCircle2, Lock] as const;

export default function HomePage() {
  const router = useRouter();
  const [startingDemo, setStartingDemo] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [aiModalOpen, setAiModalOpen] = useState(false);
  const coldStartVisible = useColdStartNotice(startingDemo);

  const handleBenchmark = async () => {
    setStartingDemo(true);
    setErrorMsg(null);
    try {
      const res = await startBenchmarkDemo();
      router.push(`/runs/${encodeURIComponent(res.run_id)}/processing`);
    } catch (err) {
      const msg = err instanceof ApiClientError ? err.message : COPY.home.benchmarkErrorFallback;
      setErrorMsg(msg);
      setStartingDemo(false);
    }
  };

  return (
    <AppShell
      headerAction={
        <a
          href={COPY.brand.repoUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex min-h-[40px] items-center rounded-button px-2 text-sm font-medium text-accent underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
        >
          {COPY.brand.repoLink}
        </a>
      }
    >
      <div className="space-y-12 sm:space-y-16">
        {/* Hero: asymmetric split on desktop (text | wider specimen), stacked on mobile */}
        <section
          aria-labelledby="hero-heading"
          className="grid items-center gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]"
        >
          <div className="space-y-6">
            <div className="space-y-4">
              <h1
                id="hero-heading"
                className="font-serif text-[32px] font-bold leading-[1.15] text-ink sm:text-[44px] sm:leading-[1.1]"
              >
                {COPY.home.headline}
              </h1>
              <p className="text-base leading-relaxed text-muted sm:text-lg">{COPY.home.subhead}</p>
            </div>

            {coldStartVisible ? (
              <Banner variant="info" title={COPY.home.connectingTitle}>
                {COPY.processing.coldStartNotice}
              </Banner>
            ) : null}

            {errorMsg ? (
              <Banner
                variant="error"
                title={COPY.home.benchmarkErrorTitle}
                actionLabel={COPY.home.retryLabel}
                onAction={handleBenchmark}
              >
                {errorMsg}
              </Banner>
            ) : null}

            <div className="flex flex-wrap items-center gap-3">
              <Button variant="primary" onClick={handleBenchmark} disabled={startingDemo}>
                {startingDemo ? COPY.home.demoCreating : COPY.home.ctaDemo}
              </Button>
              <Link href="/new" className={getButtonClasses("secondary")}>
                {COPY.home.ctaNew}
              </Link>
            </div>
          </div>

          <div>
            <ReviewSpecimen />
          </div>
        </section>

        {/* How it works (5 pipeline steps) */}
        <section aria-labelledby="how-it-works-heading" className="space-y-5">
          <div className="space-y-1">
            <h2 id="how-it-works-heading" className="font-serif text-2xl font-bold text-ink">
              {COPY.home.howItWorksTitle}
            </h2>
            <p className="text-sm text-muted">{COPY.home.howItWorksSubtitle}</p>
          </div>

          <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {COPY.home.steps.map((step, idx) => {
              const Icon = STEP_ICONS[idx];
              return (
                <li key={step.num}>
                  <Card className="flex h-full flex-col gap-2.5 p-4">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs font-medium tabular-nums text-muted">
                        {COPY.home.stepPrefix} {step.num}
                      </span>
                      <Icon className="h-4 w-4 text-accent" strokeWidth={1.5} aria-hidden="true" />
                    </div>
                    <h3 className="font-serif text-base font-bold text-ink">{step.title}</h3>
                    <p className="text-xs leading-relaxed text-muted">{step.detail}</p>
                  </Card>
                </li>
              );
            })}
          </ol>
        </section>

        {/* Time saved (strictly measured; pending until T-030 human stopwatch runs complete) */}
        <section aria-labelledby="time-saved-heading" className="space-y-5">
          <div className="space-y-1">
            <h2 id="time-saved-heading" className="font-serif text-2xl font-bold text-ink">
              {COPY.home.timeSavedTitle}
            </h2>
            <p className="text-sm text-muted">{COPY.home.timeSavedSubtitle}</p>
          </div>

          <Card className="space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              <Clock className="h-4 w-4 text-accent" strokeWidth={1.5} aria-hidden="true" />
              <span className="font-mono text-xs font-medium text-ink">
                {COPY.home.timeSavedStatus}
              </span>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              {COPY.home.timeSavedCards.map((card) => (
                <div key={card.label} className="rounded-button border border-rule bg-paper p-4">
                  <p className="font-mono text-xs text-muted">{card.label}</p>
                  <p className="mt-1 font-serif text-lg font-bold tabular-nums text-ink">
                    {card.value}
                  </p>
                </div>
              ))}
            </div>

            <p className="text-xs leading-relaxed text-muted">{COPY.home.timeSavedBody}</p>
          </Card>
        </section>

        {/* Responsible AI summary */}
        <section aria-labelledby="responsible-ai-heading" className="space-y-5">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div className="space-y-1">
              <h2 id="responsible-ai-heading" className="font-serif text-2xl font-bold text-ink">
                {COPY.home.responsibleSummaryTitle}
              </h2>
              <p className="text-sm text-muted">{COPY.home.responsibleSummarySubtitle}</p>
            </div>
            <Button variant="secondary" onClick={() => setAiModalOpen(true)}>
              {COPY.home.openDisclosureCta}
            </Button>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {COPY.home.responsibleSummaryItems.map((item) => (
              <Card key={item.title} className="space-y-1.5 p-5">
                <h3 className="font-serif text-base font-bold text-ink">{item.title}</h3>
                <p className="text-sm leading-relaxed text-muted">{item.detail}</p>
              </Card>
            ))}
          </div>
        </section>
      </div>

      <ResponsibleAiModal open={aiModalOpen} onClose={() => setAiModalOpen(false)} />
    </AppShell>
  );
}
