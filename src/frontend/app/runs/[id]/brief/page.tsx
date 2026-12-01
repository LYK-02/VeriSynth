"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import useSWR from "swr";
import { ArrowLeft, Download, FileJson, History, Printer } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { DeleteRunControl } from "@/components/DeleteRunControl";
import { BriefReportView } from "@/components/brief";
import { Banner, Button, Card, Stepper, type StepItem } from "@/components/ui";
import {
  ApiClientError,
  clearRunToken,
  fetchBriefMarkdown,
  getBriefJson,
  readRunToken,
  saveRunToken,
} from "@/lib/api";
import { COPY } from "@/lib/copy";
import type { DecisionBriefPayload } from "@/lib/types";

const BRIEF_GENERATING_STEPS: StepItem[] = [
  { id: "locked", label: "Founder Review Gate locked", state: "done" },
  {
    id: "brief",
    label: "Draft brief & re-verify quotes and SQL counts",
    state: "running",
    detail: "Checking every quoted string and number against database records",
  },
  { id: "export", label: "Ready for Markdown & JSON export", state: "waiting" },
];

function triggerBlobDownload(content: string, mimeType: string, filename: string): void {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function BriefSkeleton() {
  return (
    <AppShell>
      <div className="space-y-6">
        <Card className="space-y-4">
          <div className="space-y-1">
            <h1 className="font-serif text-2xl text-ink">{COPY.brief.generatingTitle}</h1>
            <p className="text-sm text-muted">{COPY.brief.generatingSubtitle}</p>
          </div>
          <Stepper steps={BRIEF_GENERATING_STEPS} />
        </Card>
        <div className="h-32 rounded-card border border-rule bg-rule/40" />
        <div className="h-56 rounded-card border border-rule bg-rule/40" />
      </div>
    </AppShell>
  );
}

function BriefPageContent() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const runId = params.id;

  const [token, setToken] = useState<string | null>(null);
  const [tokenChecked, setTokenChecked] = useState(false);
  const [downloadingMd, setDownloadingMd] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    const queryToken = searchParams.get("t");
    if (queryToken) {
      saveRunToken(runId, queryToken);
      setToken(queryToken);
      setTokenChecked(true);
      router.replace(`/runs/${encodeURIComponent(runId)}/brief`);
      return;
    }
    const stored = readRunToken(runId);
    if (!stored) {
      router.replace("/expired");
      return;
    }
    setToken(stored);
    setTokenChecked(true);
  }, [router, runId, searchParams]);

  const { data, error, isLoading, mutate } = useSWR<DecisionBriefPayload, ApiClientError>(
    tokenChecked && token ? [`/runs/${runId}/brief`, token] : null,
    ([, authToken]: [string, string]) => getBriefJson(runId, authToken),
    {
      refreshInterval: 0,
      revalidateOnFocus: true,
    },
  );

  useEffect(() => {
    if (!error) return;
    if (error.code === "RUN_NOT_FOUND" || error.code === "RUN_EXPIRED") {
      clearRunToken(runId);
      router.replace("/expired");
      return;
    }
    if (error.code === "NOT_LOCKED") {
      router.replace(`/runs/${encodeURIComponent(runId)}/review`);
    }
  }, [error, router, runId]);

  const safeRunPrefix = runId.replace(/[^a-zA-Z0-9_-]/g, "").slice(0, 8) || "run";

  const handleDownloadMarkdown = useCallback(async () => {
    if (!token || downloadingMd) return;
    setDownloadingMd(true);
    setActionError(null);
    try {
      const markdown = await fetchBriefMarkdown(runId, token);
      triggerBlobDownload(
        markdown,
        "text/markdown;charset=utf-8",
        `verisynth-brief-${safeRunPrefix}.md`,
      );
    } catch (err) {
      setActionError(
        err instanceof ApiClientError ? err.message : "Could not download Markdown brief.",
      );
    } finally {
      setDownloadingMd(false);
    }
  }, [downloadingMd, runId, safeRunPrefix, token]);

  const handleDownloadJson = useCallback(() => {
    if (!data) return;
    setActionError(null);
    triggerBlobDownload(
      JSON.stringify(data, null, 2),
      "application/json;charset=utf-8",
      `verisynth-brief-${safeRunPrefix}.json`,
    );
  }, [data, safeRunPrefix]);

  const isRedirectingError =
    error?.code === "NOT_LOCKED" ||
    error?.code === "RUN_NOT_FOUND" ||
    error?.code === "RUN_EXPIRED";

  if (!tokenChecked || (isLoading && !data) || (isRedirectingError && !data)) {
    return <BriefSkeleton />;
  }

  return (
    <AppShell
      headerAction={
        <DeleteRunControl runId={runId} token={token} onError={(msg) => setActionError(msg)} />
      }
    >
      <div className="space-y-6">
        <div className="flex flex-col gap-4 border-b border-rule pb-5 sm:flex-row sm:items-end sm:justify-between">
          <div className="space-y-1">
            <Link
              href={`/runs/${encodeURIComponent(runId)}/review`}
              className="inline-flex min-h-[40px] items-center gap-1.5 text-xs font-medium text-accent underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent print:hidden"
            >
              <ArrowLeft className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
              <span>{COPY.brief.backToReview}</span>
            </Link>
            <h1 className="font-serif text-3xl text-ink">{data?.title ?? COPY.brief.heading}</h1>
            <p className="font-mono text-xs text-muted">Run {runId.slice(0, 8)}</p>
          </div>

          <div className="flex flex-wrap items-center gap-2 print:hidden">
            <Button
              variant="primary"
              onClick={() => void handleDownloadMarkdown()}
              disabled={!data || downloadingMd}
            >
              <Download className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
              <span>{downloadingMd ? COPY.brief.downloadingMd : COPY.brief.downloadMd}</span>
            </Button>

            <Button variant="secondary" onClick={handleDownloadJson} disabled={!data}>
              <FileJson className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
              <span>{COPY.brief.downloadJson}</span>
            </Button>

            <Button
              variant="secondary"
              onClick={() => window.print()}
              disabled={!data}
              className="px-3"
            >
              <Printer className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
              <span>{COPY.brief.printButton}</span>
            </Button>

            <Link
              href={`/runs/${encodeURIComponent(runId)}/audit`}
              className="inline-flex min-h-[40px] items-center justify-center gap-2 rounded-button border border-accent bg-surface px-4 py-2 text-sm font-medium text-accent transition-colors duration-fast hover:bg-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
            >
              <History className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
              <span>{COPY.brief.viewAuditLog}</span>
            </Link>
          </div>
        </div>

        {error && !data ? (
          <Banner
            variant="error"
            title="Could not generate decision brief"
            actionLabel="Retry"
            onAction={() => void mutate()}
          >
            {error.message}
          </Banner>
        ) : null}

        {actionError ? (
          <Banner variant="error" title="Action failed">
            {actionError}
          </Banner>
        ) : null}

        {data ? <BriefReportView brief={data} /> : null}
      </div>
    </AppShell>
  );
}

export default function BriefPage() {
  return (
    <Suspense fallback={<BriefSkeleton />}>
      <BriefPageContent />
    </Suspense>
  );
}
