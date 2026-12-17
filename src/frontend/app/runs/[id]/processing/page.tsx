"use client";

import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import useSWR from "swr";
import { Trash2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import {
  Banner,
  Button,
  Card,
  Modal,
  Stepper,
  type StepItem,
  type StepState,
} from "@/components/ui";
import {
  ApiClientError,
  clearRunToken,
  deleteRun,
  getRunStatus,
  readRunToken,
  retryRun,
  saveRunToken,
} from "@/lib/api";
import { COPY } from "@/lib/copy";
import type { RunState, RunStatusResponse } from "@/lib/types";
import { useColdStartNotice } from "@/lib/useColdStartNotice";

const BASE_STAGE_SEQUENCE = [
  { id: "ingest", label: "Ingest & validate" },
  { id: "scrub", label: "Local PII scrub & speaker turns" },
  { id: "extract", label: "Extract candidate claims" },
  { id: "verify", label: "Deterministic quote verification" },
  { id: "cluster", label: "Cluster themes & SQL recount" },
  { id: "review", label: "Open Review Gate" },
] as const;

const AUDIO_STAGE_SEQUENCE = [
  { id: "ingest", label: "Ingest & validate" },
  { id: "scrub", label: "Local PII scrub & speaker turns" },
  { id: "transcribe", label: "Transcribe audio (Groq Whisper)" },
  { id: "extract", label: "Extract candidate claims" },
  { id: "verify", label: "Deterministic quote verification" },
  { id: "cluster", label: "Cluster themes & SQL recount" },
  { id: "review", label: "Open Review Gate" },
] as const;

function buildStepperItems(data: RunStatusResponse | undefined): StepItem[] {
  const showTranscribe =
    data?.state === "transcribing" ||
    data?.failed_stage === "transcribe" ||
    Boolean(data?.events.some((evt) => evt.stage === "transcribe"));
  const sequence = showTranscribe ? AUDIO_STAGE_SEQUENCE : BASE_STAGE_SEQUENCE;

  if (!data) {
    return sequence.map((step, idx) => ({
      id: step.id,
      label: step.label,
      state: idx === 0 ? "running" : "waiting",
    }));
  }

  const stageIndexByState: Record<string, number> = showTranscribe
    ? {
        created: 0,
        ingesting: 0,
        scrubbing: 1,
        transcribing: 2,
        extracting: 3,
        verifying: 4,
        clustering: 5,
        awaiting_review: 6,
        locked: 6,
        generating_brief: 6,
        complete: 6,
      }
    : {
        created: 0,
        ingesting: 0,
        scrubbing: 1,
        transcribing: 2,
        extracting: 2,
        verifying: 3,
        clustering: 4,
        awaiting_review: 5,
        locked: 5,
        generating_brief: 5,
        complete: 5,
      };

  const failedStage = data.failed_stage;
  const isFailed = data.state === "failed_retryable" || data.state === "failed_final";
  const failedIndex = failedStage ? sequence.findIndex((step) => step.id === failedStage) : -1;
  const activeIndex = isFailed ? Math.max(0, failedIndex) : (stageIndexByState[data.state] ?? 0);

  return sequence.map((step, idx) => {
    let state: StepState = "waiting";
    if (
      data.state === "awaiting_review" ||
      data.state === "locked" ||
      data.state === "generating_brief" ||
      data.state === "complete"
    ) {
      state = "done";
    } else if (isFailed) {
      if (idx < activeIndex) state = "done";
      else if (idx === activeIndex) state = "failed";
      else state = "waiting";
    } else {
      if (idx < activeIndex) state = "done";
      else if (idx === activeIndex) state = "running";
      else state = "waiting";
    }

    const detail =
      step.id === "extract" && data.counts.claims_total > 0
        ? `${data.counts.claims_total} claims (${data.counts.verified_claims} verified)`
        : undefined;

    return {
      id: step.id,
      label: step.label,
      state,
      detail,
    };
  });
}

function isTerminalReviewReady(state: RunState): boolean {
  return (
    state === "awaiting_review" ||
    state === "locked" ||
    state === "generating_brief" ||
    state === "complete"
  );
}

function ProcessingSkeleton() {
  return (
    <AppShell>
      <div className="mx-auto max-w-2xl space-y-4">
        <div className="h-10 w-64 rounded-card border border-rule bg-rule/40" />
        <div className="h-64 w-full rounded-card border border-rule bg-rule/40" />
      </div>
    </AppShell>
  );
}

function ProcessingContent() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const runId = params.id;

  const [token, setToken] = useState<string | null>(null);
  const [tokenChecked, setTokenChecked] = useState(false);
  const [pollIntervalMs, setPollIntervalMs] = useState<number>(2000);
  const [retrying, setRetrying] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const redirectTriggered = useRef(false);
  const retryHoldUntilRef = useRef(0);

  // Sync optional ?t=<token> query param to sessionStorage and strip URL token per APP_FLOW.md
  useEffect(() => {
    const queryToken = searchParams.get("t");
    if (queryToken) {
      saveRunToken(runId, queryToken);
      setToken(queryToken);
      setTokenChecked(true);
      router.replace(`/runs/${runId}/processing`);
      return;
    }
    const stored = readRunToken(runId);
    if (!stored) {
      router.replace("/expired");
      return;
    }
    setToken(stored);
    setTokenChecked(true);
  }, [runId, searchParams, router]);

  // Switch polling cadence from 2s to 4s after 60s
  useEffect(() => {
    const slowdownTimer = window.setTimeout(() => setPollIntervalMs(4000), 60_000);
    return () => {
      window.clearTimeout(slowdownTimer);
    };
  }, []);

  const { data, error, isLoading, mutate } = useSWR<RunStatusResponse, ApiClientError>(
    tokenChecked && token ? [`/runs/${runId}`, token] : null,
    ([, authToken]: [string, string]) => getRunStatus(runId, authToken),
    {
      refreshInterval: (latest) => {
        if (latest && latest.state !== "failed_retryable") {
          retryHoldUntilRef.current = 0;
        }
        if (latest?.state === "failed_retryable" && Date.now() < retryHoldUntilRef.current) {
          return pollIntervalMs;
        }
        if (
          latest &&
          (isTerminalReviewReady(latest.state) ||
            latest.state === "failed_final" ||
            latest.state === "failed_retryable" ||
            latest.state === "expired" ||
            latest.state === "deleted")
        ) {
          return 0;
        }
        return pollIntervalMs;
      },
      revalidateOnFocus: true,
    },
  );
  const coldStartVisible = useColdStartNotice(tokenChecked && isLoading && !data);

  useEffect(() => {
    if (error && (error.code === "RUN_NOT_FOUND" || error.code === "RUN_EXPIRED")) {
      clearRunToken(runId);
      router.replace("/expired");
      return;
    }
    if (data && (data.state === "expired" || data.state === "deleted")) {
      clearRunToken(runId);
      router.replace("/expired");
      return;
    }
    if (data && isTerminalReviewReady(data.state) && !redirectTriggered.current) {
      redirectTriggered.current = true;
      router.replace(`/runs/${runId}/review`);
    }
  }, [data, error, router, runId]);

  const handleRetry = useCallback(async () => {
    if (!token) return;
    setRetrying(true);
    setActionError(null);
    retryHoldUntilRef.current = Date.now() + 8000;
    try {
      await retryRun(runId, token);
      await mutate();
    } catch (err) {
      retryHoldUntilRef.current = 0;
      setActionError(err instanceof ApiClientError ? err.message : "Could not retry stage.");
    } finally {
      setRetrying(false);
    }
  }, [mutate, runId, token]);

  const handleDelete = useCallback(async () => {
    if (!token) return;
    setDeleting(true);
    try {
      await deleteRun(runId, token);
      router.replace("/");
    } catch (err) {
      setActionError(err instanceof ApiClientError ? err.message : "Failed to delete run.");
      setDeleting(false);
      setDeleteModalOpen(false);
    }
  }, [router, runId, token]);

  const steps = useMemo(() => buildStepperItems(data), [data]);
  const latestEvent = data && data.events.length > 0 ? data.events[data.events.length - 1] : null;
  const failoverEvent = data?.events.find(
    (evt) =>
      evt.level === "warning" &&
      (evt.message.toLowerCase().includes("switching") ||
        evt.message.toLowerCase().includes("switched")),
  );

  if (!tokenChecked) {
    return <ProcessingSkeleton />;
  }

  return (
    <AppShell
      headerAction={
        <Button variant="danger-outline" onClick={() => setDeleteModalOpen(true)}>
          <Trash2 className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
          <span>{COPY.brand.deleteRunButton}</span>
        </Button>
      }
    >
      <div className="mx-auto max-w-2xl space-y-6">
        <header className="space-y-2">
          <h1 className="font-serif text-3xl text-ink">{COPY.processing.heading}</h1>
          <p className="text-sm text-muted">{COPY.processing.subheading}</p>
        </header>

        {isLoading && !data && coldStartVisible ? (
          <Banner variant="info" title="Connecting">
            {COPY.processing.coldStartNotice}
          </Banner>
        ) : null}

        {error ? (
          <Banner
            variant="error"
            title="Unable to fetch progress"
            actionLabel="Retry fetch"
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

        {failoverEvent ? (
          <Banner variant="warning" title="Model failover active">
            {failoverEvent.message}
          </Banner>
        ) : null}

        {data?.state === "failed_retryable" ? (
          <Banner
            variant="error"
            title={COPY.processing.failedRetryableTitle}
            actionLabel={retrying ? COPY.processing.retryingButton : COPY.processing.retryButton}
            actionDisabled={retrying}
            onAction={() => void handleRetry()}
          >
            Failed during <span className="font-mono">{data.failed_stage ?? "pipeline"}</span> (
            <span className="font-mono">{data.error_code ?? "PROVIDER_UNAVAILABLE"}</span>). Prior
            stage results are preserved.
          </Banner>
        ) : null}

        {data?.state === "failed_final" ? (
          <Banner variant="error" title={COPY.processing.failedFinalTitle}>
            <div className="space-y-2">
              <p>
                Stage <span className="font-mono">{data.failed_stage ?? "ingest"}</span> failed (
                <span className="font-mono">{data.error_code ?? "VALIDATION_ERROR"}</span>).
              </p>
              <Link
                href="/new"
                className="inline-flex min-h-[40px] items-center font-medium text-accent underline underline-offset-4"
              >
                {COPY.processing.startOverButton}
              </Link>
            </div>
          </Banner>
        ) : null}

        {data && isTerminalReviewReady(data.state) ? (
          <Banner variant="info" title="Ready for review">
            {COPY.processing.redirectingNote}
          </Banner>
        ) : null}

        <Card className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-rule pb-3 text-sm">
            <span className="text-ink" aria-live="polite">
              {latestEvent ? latestEvent.message : COPY.processing.noEventsYet}
            </span>
            <span className="font-mono text-xs text-muted">
              {COPY.processing.providerPrefix}{" "}
              {data?.provider ? data.provider : COPY.processing.providerWaiting}
            </span>
          </div>

          {isLoading && !data ? (
            <div className="space-y-3" aria-label="Loading pipeline stages">
              {[0, 1, 2, 3].map((slot) => (
                <div key={slot} className="h-14 rounded-card border border-rule bg-rule/40" />
              ))}
            </div>
          ) : (
            <Stepper steps={steps} />
          )}

          <details className="rounded-card border border-rule bg-paper px-4 py-3">
            <summary className="cursor-pointer font-mono text-xs font-medium text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent">
              {COPY.processing.collapsedLogTitle} ({data?.events.length ?? 0})
            </summary>
            {data && data.events.length > 0 ? (
              <ul className="mt-3 space-y-1.5 font-mono text-xs text-muted">
                {data.events.map((evt) => (
                  <li key={evt.id}>
                    [{evt.stage}] {evt.message}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-xs text-muted">{COPY.processing.noEventsYet}</p>
            )}
          </details>
        </Card>
      </div>

      <Modal
        open={deleteModalOpen}
        onClose={() => setDeleteModalOpen(false)}
        title={COPY.processing.deleteConfirmTitle}
        footer={
          <>
            <Button variant="secondary" onClick={() => setDeleteModalOpen(false)}>
              {COPY.processing.deleteCancel}
            </Button>
            <Button
              variant="danger-outline"
              onClick={() => void handleDelete()}
              disabled={deleting}
            >
              {COPY.processing.deleteConfirmAction}
            </Button>
          </>
        }
      >
        <p>{COPY.processing.deleteConfirmBody}</p>
      </Modal>
    </AppShell>
  );
}

export default function ProcessingPage() {
  return (
    <Suspense fallback={<ProcessingSkeleton />}>
      <ProcessingContent />
    </Suspense>
  );
}
