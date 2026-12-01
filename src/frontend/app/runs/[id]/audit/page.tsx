"use client";

import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import useSWR from "swr";
import { ArrowLeft, Download } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { DeleteRunControl } from "@/components/DeleteRunControl";
import { Badge, Banner, Button, Card, type BadgeVariant } from "@/components/ui";
import {
  ApiClientError,
  clearRunToken,
  getAuditLog,
  getReviewPayload,
  readRunToken,
  saveRunToken,
} from "@/lib/api";
import { COPY } from "@/lib/copy";
import type { AuditDecision, AuditLogResponse, ReviewPayload } from "@/lib/types";

const PAGE_SIZE = 100;

const ACTION_BADGE_MAP: Record<string, { variant: BadgeVariant; label: string }> = {
  approve: { variant: "verified", label: "Approve" },
  reject: { variant: "rejected", label: "Reject" },
  undo: { variant: "weak", label: "Undo" },
  rename: { variant: "proposed", label: "Rename" },
  merge: { variant: "verified", label: "Merge" },
  split: { variant: "weak", label: "Split" },
  lock: { variant: "verified", label: "Lock" },
  retry_stage: { variant: "proposed", label: "Retry" },
};

const FILTER_ORDER = [
  "all",
  "approve",
  "reject",
  "undo",
  "rename",
  "merge",
  "split",
  "lock",
  "retry_stage",
] as const;

function formatTimestamp(iso: string): string {
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function asStr(val: unknown): string | null {
  return typeof val === "string" && val.trim() ? val.trim() : null;
}

function asNum(val: unknown): number | null {
  return typeof val === "number" && Number.isFinite(val) ? val : null;
}

function buildThemeTitleMap(
  decisions: AuditDecision[],
  review?: ReviewPayload,
): Record<string, string> {
  const titles: Record<string, string> = {};
  for (const dec of decisions) {
    const afterTitle = asStr(dec.after.title);
    if (dec.theme_id && afterTitle) {
      titles[dec.theme_id] = afterTitle;
    }
    const sources = dec.before.sources;
    if (Array.isArray(sources)) {
      for (const src of sources) {
        if (src && typeof src === "object") {
          const id = asStr((src as Record<string, unknown>).id);
          const title = asStr((src as Record<string, unknown>).title);
          if (id && title) titles[id] = title;
        }
      }
    }
    const beforeTitle = asStr(dec.before.title);
    if (dec.theme_id && beforeTitle && !titles[dec.theme_id]) {
      titles[dec.theme_id] = beforeTitle;
    }
    const newThemes = dec.after.new_themes;
    if (Array.isArray(newThemes)) {
      for (const child of newThemes) {
        if (child && typeof child === "object") {
          const cid = asStr((child as Record<string, unknown>).theme_id);
          const ctitle = asStr((child as Record<string, unknown>).title);
          if (cid && ctitle) titles[cid] = ctitle;
        }
      }
    }
  }
  if (review) {
    for (const theme of review.themes) {
      titles[theme.id] = theme.title;
    }
    for (const rej of review.rejected_themes) {
      titles[rej.id] = rej.title;
    }
  }
  return titles;
}

function resolveThemeLabel(dec: AuditDecision, titleMap: Record<string, string>): string {
  if (dec.action === "lock" || dec.action === "retry_stage") {
    return "Run";
  }
  if (dec.theme_id && titleMap[dec.theme_id]) {
    return titleMap[dec.theme_id];
  }
  const afterTitle = asStr(dec.after.title);
  if (afterTitle) return afterTitle;
  const beforeTitle = asStr(dec.before.title);
  if (beforeTitle) return beforeTitle;
  return dec.theme_id ? dec.theme_id.slice(0, 8) : "—";
}

function formatBeforeAfter(dec: AuditDecision): string {
  const { action, before, after } = dec;
  if (action === "rename") {
    return `"${asStr(before.title) ?? "?"}" → "${asStr(after.title) ?? "?"}"`;
  }
  if (action === "merge") {
    const sources = Array.isArray(before.sources) ? before.sources : [];
    const sourceNames = sources
      .map((s) => (s && typeof s === "object" ? asStr((s as Record<string, unknown>).title) : null))
      .filter((x): x is string => Boolean(x));
    const left =
      sourceNames.length > 0 ? sourceNames.join(" + ") : `${sources.length} source themes`;
    return `${left} → "${asStr(after.title) ?? "Merged theme"}"`;
  }
  if (action === "split") {
    const children = Array.isArray(after.new_themes) ? after.new_themes : [];
    const childNames = children
      .map((c) => (c && typeof c === "object" ? asStr((c as Record<string, unknown>).title) : null))
      .filter((x): x is string => Boolean(x));
    const right = childNames.length > 0 ? childNames.join(", ") : `${children.length} new themes`;
    return `"${asStr(before.title) ?? "Theme"}" → ${right}`;
  }
  if (action === "lock") {
    return `${asStr(before.state) ?? "awaiting_review"} → ${asStr(after.state) ?? "locked"}`;
  }
  if (action === "retry_stage") {
    const stage = asStr(after.resume_stage) ?? asStr(before.failed_stage) ?? "stage";
    return `failed (${stage}) → retrying`;
  }
  const bStatus = asStr(before.status) ?? asStr(before.state) ?? "?";
  const aStatus = asStr(after.status) ?? asStr(after.state) ?? "?";
  const bVer = asNum(before.version);
  const aVer = asNum(after.version);
  const verSuffix = bVer !== null && aVer !== null ? ` (v${bVer} → v${aVer})` : "";
  return `${bStatus} → ${aStatus}${verSuffix}`;
}

function csvSafeCell(value: string): string {
  const normalized = value.replace(/\r?\n/g, " ");
  const safe = /^[=+\-@\t\r]/.test(normalized.trimStart()) ? `'${normalized}` : normalized;
  return `"${safe.replace(/"/g, '""')}"`;
}

function AuditSkeleton() {
  return (
    <AppShell>
      <div className="space-y-6">
        <div className="h-14 w-72 rounded-card border border-rule bg-rule/40" />
        <div className="h-64 rounded-card border border-rule bg-rule/40" />
      </div>
    </AppShell>
  );
}

function AuditLogContent() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const runId = params.id;

  const [token, setToken] = useState<string | null>(null);
  const [tokenChecked, setTokenChecked] = useState(false);
  const [offset, setOffset] = useState(0);
  const [actionFilter, setActionFilter] = useState<string>("all");
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    const queryToken = searchParams.get("t");
    if (queryToken) {
      saveRunToken(runId, queryToken);
      setToken(queryToken);
      setTokenChecked(true);
      router.replace(`/runs/${encodeURIComponent(runId)}/audit`);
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

  const { data, error, isLoading, mutate } = useSWR<AuditLogResponse, ApiClientError>(
    tokenChecked && token ? [`/runs/${runId}/audit`, token, offset] : null,
    ([, authToken, pageOffset]: [string, string, number]) =>
      getAuditLog(runId, authToken, PAGE_SIZE, pageOffset),
    {
      refreshInterval: 0,
      revalidateOnFocus: true,
    },
  );

  // Best-effort review lookup to resolve human-readable theme titles for approve/reject rows
  const { data: reviewData } = useSWR<ReviewPayload, ApiClientError>(
    tokenChecked && token ? [`/runs/${runId}/review`, token] : null,
    ([, authToken]: [string, string]) => getReviewPayload(runId, authToken),
    {
      refreshInterval: 0,
      revalidateOnFocus: false,
      shouldRetryOnError: false,
    },
  );

  useEffect(() => {
    if (!error) return;
    if (error.code === "RUN_NOT_FOUND" || error.code === "RUN_EXPIRED") {
      clearRunToken(runId);
      router.replace("/expired");
    }
  }, [error, router, runId]);

  const decisions = useMemo(() => data?.decisions ?? [], [data]);
  const titleMap = useMemo(
    () => buildThemeTitleMap(decisions, reviewData),
    [decisions, reviewData],
  );

  const actionCounts = useMemo(() => {
    const counts: Record<string, number> = { all: decisions.length };
    for (const dec of decisions) {
      counts[dec.action] = (counts[dec.action] ?? 0) + 1;
    }
    return counts;
  }, [decisions]);

  const filteredDecisions = useMemo(
    () =>
      actionFilter === "all" ? decisions : decisions.filter((dec) => dec.action === actionFilter),
    [actionFilter, decisions],
  );

  const isLockedOrComplete = Boolean(
    reviewData &&
    (reviewData.run.state === "locked" ||
      reviewData.run.state === "generating_brief" ||
      reviewData.run.state === "complete"),
  );

  const safeRunPrefix = runId.replace(/[^a-zA-Z0-9_-]/g, "").slice(0, 8) || "run";

  const handleExportCsv = useCallback(() => {
    if (filteredDecisions.length === 0) return;
    const header = ["id", "time", "action", "theme", "before_after", "note"]
      .map(csvSafeCell)
      .join(",");
    const rows = filteredDecisions.map((dec) =>
      [
        String(dec.id),
        dec.created_at,
        dec.action,
        resolveThemeLabel(dec, titleMap),
        formatBeforeAfter(dec),
        dec.note ?? "",
      ]
        .map(csvSafeCell)
        .join(","),
    );
    const csv = [header, ...rows].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `verisynth-audit-${safeRunPrefix}.csv`;
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }, [filteredDecisions, safeRunPrefix, titleMap]);

  if (!tokenChecked || (isLoading && !data)) {
    return <AuditSkeleton />;
  }

  const totalCount = data?.total ?? 0;
  const hasPrev = offset > 0;
  const hasNext = offset + decisions.length < totalCount;

  return (
    <AppShell
      headerAction={
        <DeleteRunControl runId={runId} token={token} onError={(msg) => setActionError(msg)} />
      }
    >
      <div className="space-y-6">
        <div className="flex flex-col gap-4 border-b border-rule pb-5 sm:flex-row sm:items-end sm:justify-between">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-3">
              {isLockedOrComplete ? (
                <>
                  <Link
                    href={`/runs/${encodeURIComponent(runId)}/brief`}
                    className="inline-flex min-h-[40px] items-center gap-1.5 text-xs font-medium text-accent underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                  >
                    <ArrowLeft className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
                    <span>{COPY.audit.backToBrief}</span>
                  </Link>
                  <span className="text-rule" aria-hidden="true">
                    /
                  </span>
                </>
              ) : null}
              <Link
                href={`/runs/${encodeURIComponent(runId)}/review`}
                className="inline-flex min-h-[40px] items-center gap-1.5 text-xs font-medium text-accent underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
              >
                {!isLockedOrComplete ? (
                  <ArrowLeft className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
                ) : null}
                <span>{COPY.audit.backToReview}</span>
              </Link>
            </div>
            <h1 className="font-serif text-3xl text-ink">{COPY.audit.heading}</h1>
            <p className="text-sm text-muted">{COPY.audit.subheading}</p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <span className="font-mono text-xs tabular-nums text-muted">
              {totalCount} decision{totalCount === 1 ? "" : "s"}
            </span>
            <Button
              variant="secondary"
              onClick={handleExportCsv}
              disabled={filteredDecisions.length === 0}
            >
              <Download className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
              <span>{COPY.audit.exportCsv}</span>
            </Button>
          </div>
        </div>

        {error && !data ? (
          <Banner
            variant="error"
            title="Could not load audit log"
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

        {/* Action filter buttons */}
        {decisions.length > 0 ? (
          <div
            role="group"
            aria-label="Filter decisions by action"
            className="flex flex-wrap items-center gap-2"
          >
            {FILTER_ORDER.filter((key) => key === "all" || (actionCounts[key] ?? 0) > 0).map(
              (key) => {
                const count = actionCounts[key] ?? 0;
                const active = actionFilter === key;
                const label =
                  key === "all" ? COPY.audit.filterAll : (ACTION_BADGE_MAP[key]?.label ?? key);
                return (
                  <button
                    key={key}
                    type="button"
                    aria-pressed={active}
                    onClick={() => setActionFilter(key)}
                    className={[
                      "inline-flex min-h-[40px] items-center gap-1.5 rounded-button border px-3 py-1.5 text-xs font-medium transition-colors duration-fast focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent",
                      active
                        ? "border-accent bg-accent text-surface"
                        : "border-rule bg-surface text-ink hover:bg-paper",
                    ].join(" ")}
                  >
                    <span>{label}</span>
                    <span className="font-mono tabular-nums opacity-80">{count}</span>
                  </button>
                );
              },
            )}
          </div>
        ) : null}

        {decisions.length === 0 ? (
          <Card className="space-y-2 py-10 text-center">
            <h2 className="font-serif text-lg text-ink">{COPY.audit.emptyTitle}</h2>
            <p className="text-sm text-muted">{COPY.audit.emptyBody}</p>
          </Card>
        ) : filteredDecisions.length === 0 ? (
          <Card className="space-y-3 py-10 text-center">
            <h2 className="font-serif text-lg text-ink">No decisions match this filter</h2>
            <div>
              <Button variant="secondary" onClick={() => setActionFilter("all")}>
                Show all decisions
              </Button>
            </div>
          </Card>
        ) : (
          <>
            {/* Desktop / tablet table */}
            <div className="hidden overflow-hidden rounded-card border border-rule bg-surface shadow-subtle md:block">
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-sm">
                  <thead>
                    <tr className="border-b border-rule bg-paper text-xs font-medium text-muted">
                      <th scope="col" className="px-4 py-3">
                        {COPY.audit.colTime}
                      </th>
                      <th scope="col" className="px-4 py-3">
                        {COPY.audit.colAction}
                      </th>
                      <th scope="col" className="px-4 py-3">
                        {COPY.audit.colTheme}
                      </th>
                      <th scope="col" className="px-4 py-3">
                        {COPY.audit.colChange}
                      </th>
                      <th scope="col" className="px-4 py-3">
                        {COPY.audit.colNote}
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-rule">
                    {filteredDecisions.map((dec) => {
                      const badge = ACTION_BADGE_MAP[dec.action] ?? {
                        variant: "proposed" as const,
                        label: dec.action,
                      };
                      return (
                        <tr key={dec.id} className="align-top hover:bg-paper/60">
                          <td className="whitespace-nowrap px-4 py-3 font-mono text-xs tabular-nums text-muted">
                            {formatTimestamp(dec.created_at)}
                          </td>
                          <td className="whitespace-nowrap px-4 py-3">
                            <Badge variant={badge.variant} label={badge.label} />
                          </td>
                          <td className="px-4 py-3 font-medium text-ink">
                            {resolveThemeLabel(dec, titleMap)}
                          </td>
                          <td className="px-4 py-3 font-mono text-xs text-ink">
                            {formatBeforeAfter(dec)}
                          </td>
                          <td className="px-4 py-3 text-xs text-muted">
                            {dec.note ? dec.note : "—"}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Mobile stacked cards (375px zero horizontal overflow) */}
            <div className="space-y-3 md:hidden">
              {filteredDecisions.map((dec) => {
                const badge = ACTION_BADGE_MAP[dec.action] ?? {
                  variant: "proposed" as const,
                  label: dec.action,
                };
                return (
                  <Card key={dec.id} as="article" className="space-y-2 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <Badge variant={badge.variant} label={badge.label} />
                      <span className="font-mono text-xs tabular-nums text-muted">
                        {formatTimestamp(dec.created_at)}
                      </span>
                    </div>
                    <p className="text-sm font-medium text-ink">
                      {resolveThemeLabel(dec, titleMap)}
                    </p>
                    <p className="font-mono text-xs text-ink">{formatBeforeAfter(dec)}</p>
                    {dec.note ? <p className="text-xs text-muted">Note: {dec.note}</p> : null}
                  </Card>
                );
              })}
            </div>

            {hasPrev || hasNext ? (
              <div className="flex items-center justify-between gap-4">
                <Button
                  variant="secondary"
                  disabled={!hasPrev}
                  onClick={() => {
                    setActionFilter("all");
                    setOffset((prev) => Math.max(0, prev - PAGE_SIZE));
                  }}
                >
                  {COPY.audit.previousPage}
                </Button>
                <span className="font-mono text-xs tabular-nums text-muted">
                  Showing {offset + 1}-{offset + decisions.length} of {totalCount}
                </span>
                <Button
                  variant="secondary"
                  disabled={!hasNext}
                  onClick={() => {
                    setActionFilter("all");
                    setOffset((prev) => prev + PAGE_SIZE);
                  }}
                >
                  {COPY.audit.nextPage}
                </Button>
              </div>
            ) : null}
          </>
        )}
      </div>
    </AppShell>
  );
}

export default function AuditLogPage() {
  return (
    <Suspense fallback={<AuditSkeleton />}>
      <AuditLogContent />
    </Suspense>
  );
}
