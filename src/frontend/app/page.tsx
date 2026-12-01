"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { Banner, Button, Card } from "@/components/ui";
import { ApiClientError, startBenchmarkDemo } from "@/lib/api";
import { COPY } from "@/lib/copy";
import { useColdStartNotice } from "@/lib/useColdStartNotice";

export default function HomePage() {
  const router = useRouter();
  const [startingDemo, setStartingDemo] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const coldStartVisible = useColdStartNotice(startingDemo);

  const handleBenchmark = async () => {
    setStartingDemo(true);
    setErrorMsg(null);
    try {
      const res = await startBenchmarkDemo();
      router.push(`/runs/${res.run_id}/processing`);
    } catch (err) {
      const msg =
        err instanceof ApiClientError
          ? err.message
          : "Could not start the benchmark run. Verify the backend server is running.";
      setErrorMsg(msg);
      setStartingDemo(false);
    }
  };

  return (
    <AppShell>
      <div className="mx-auto max-w-3xl space-y-6">
        <Card className="space-y-5">
          <h1 className="font-serif text-3xl text-ink sm:text-4xl">{COPY.home.headline}</h1>
          <p className="text-base leading-relaxed text-muted sm:text-lg">{COPY.home.subhead}</p>

          {coldStartVisible ? (
            <Banner variant="info" title="Connecting">
              {COPY.processing.coldStartNotice}
            </Banner>
          ) : null}

          {errorMsg ? (
            <Banner
              variant="error"
              title="Benchmark unavailable"
              actionLabel="Retry"
              onAction={handleBenchmark}
            >
              {errorMsg}
            </Banner>
          ) : null}

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Button variant="primary" onClick={handleBenchmark} disabled={startingDemo}>
              {startingDemo ? COPY.home.demoCreating : COPY.home.ctaDemo}
            </Button>
            <Link
              href="/new"
              className="inline-flex min-h-[40px] items-center justify-center rounded-button border border-accent bg-surface px-4 py-2 text-sm font-medium text-accent transition-colors duration-fast hover:bg-accent-tint focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-paper"
            >
              {COPY.home.ctaNew}
            </Link>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
