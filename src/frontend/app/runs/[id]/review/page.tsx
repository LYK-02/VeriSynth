"use client";

import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import useSWR from "swr";
import { ArrowLeft, Check, Keyboard, Lock, X } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import {
  EvidencePanel,
  HypothesisAuditSection,
  MergeThemesModal,
  ShortcutsModal,
  SplitThemeDrawer,
  ThemeRow,
} from "@/components/review";
import { Badge, Banner, Button, Card, Modal, Toast } from "@/components/ui";
import {
  ApiClientError,
  clearRunToken,
  createIdempotencyKey,
  decideTheme,
  getReviewPayload,
  lockReview,
  mergeThemes,
  readRunToken,
  renameTheme,
  saveRunToken,
  splitTheme,
} from "@/lib/api";
import { COPY } from "@/lib/copy";
import type { ReviewPayload, SplitGroupInput } from "@/lib/types";

type ToastState = {
  message: string;
  undo?:
    | { kind: "decision"; themeId: string; expectedVersion: number }
    | { kind: "rename"; themeId: string; expectedVersion: number; previousTitle: string };
} | null;

type ViewportTier = "mobile" | "tablet" | "desktop";

function ReviewSkeleton() {
  return (
    <AppShell wide>
      <div className="space-y-6">
        <div className="h-16 w-full rounded-card border border-rule bg-surface" />
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
          <div className="space-y-3">
            <div className="h-28 rounded-card border border-rule bg-surface" />
            <div className="h-36 rounded-card border border-rule bg-surface" />
            <div className="h-36 rounded-card border border-rule bg-surface" />
          </div>
          <div className="h-96 rounded-card border border-rule bg-surface" />
        </div>
      </div>
    </AppShell>
  );
}

function ReviewGateContent() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const runId = params.id;

  const [token, setToken] = useState<string | null>(null);
  const [tokenChecked, setTokenChecked] = useState(false);
  const [selectedThemeId, setSelectedThemeId] = useState<string | null>(null);
  const [viewportTier, setViewportTier] = useState<ViewportTier>("desktop");
  const [mobileEvidenceOpen, setMobileEvidenceOpen] = useState(false);
  const [tabletDrawerOpen, setTabletDrawerOpen] = useState(false);

  const [rejectTargetId, setRejectTargetId] = useState<string | null>(null);
  const [mergeModalIds, setMergeModalIds] = useState<string[] | null>(null);
  const [splitThemeId, setSplitThemeId] = useState<string | null>(null);
  const [shortcutsOpen, setShortcutsOpen] = useState(false);

  const [inFlightThemeIds, setInFlightThemeIds] = useState<Record<string, boolean>>({});
  const inFlightRef = useRef<Set<string>>(new Set());
  const didInitThemeRef = useRef(false);
  const [modalSubmitting, setModalSubmitting] = useState(false);
  const [locking, setLocking] = useState(false);

  const [actionError, setActionError] = useState<string | null>(null);
  const [toast, setToast] = useState<ToastState>(null);
  const [announcement, setAnnouncement] = useState("");

  // Detect mobile (<640) vs tablet (640-1023) vs desktop (>=1024)
  useEffect(() => {
    const updateTier = () => {
      if (window.innerWidth < 640) setViewportTier("mobile");
      else if (window.innerWidth < 1024) setViewportTier("tablet");
      else setViewportTier("desktop");
    };
    updateTier();
    window.addEventListener("resize", updateTier);
    return () => window.removeEventListener("resize", updateTier);
  }, []);

  // Capture optional ?t= token to sessionStorage and strip URL token
  useEffect(() => {
    const queryToken = searchParams.get("t");
    if (queryToken) {
      saveRunToken(runId, queryToken);
      setToken(queryToken);
      setTokenChecked(true);
      router.replace(`/runs/${encodeURIComponent(runId)}/review`);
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

  const { data, error, isLoading, mutate } = useSWR<ReviewPayload, ApiClientError>(
    tokenChecked && token ? [`/runs/${runId}/review`, token] : null,
    ([, authToken]: [string, string]) => getReviewPayload(runId, authToken),
    {
      refreshInterval: 0,
      revalidateOnFocus: true,
    },
  );

  // Guard expired / deleted / not-ready runs
  useEffect(() => {
    if (!error) return;
    if (error.code === "RUN_NOT_FOUND" || error.code === "RUN_EXPIRED") {
      clearRunToken(runId);
      router.replace("/expired");
      return;
    }
    if (error.code === "NOT_READY") {
      router.replace(`/runs/${encodeURIComponent(runId)}/processing`);
    }
  }, [error, router, runId]);

  const activeThemes = useMemo(() => data?.themes ?? [], [data]);
  const rejectedThemes = useMemo(() => data?.rejected_themes ?? [], [data]);
  const isLocked = Boolean(data && data.run.state !== "awaiting_review");
  const undecidedCount = useMemo(
    () => activeThemes.filter((t) => t.status === "proposed").length,
    [activeThemes],
  );

  // Initialize selected theme once from ?theme= or first active theme, and handle invalid selection
  useEffect(() => {
    if (activeThemes.length === 0) {
      setSelectedThemeId(null);
      return;
    }
    if (!didInitThemeRef.current) {
      didInitThemeRef.current = true;
      const urlTheme = searchParams.get("theme");
      if (urlTheme && activeThemes.some((t) => t.id === urlTheme)) {
        setSelectedThemeId(urlTheme);
        return;
      }
      setSelectedThemeId(activeThemes[0].id);
      return;
    }
    setSelectedThemeId((prev) =>
      prev && activeThemes.some((t) => t.id === prev) ? prev : activeThemes[0].id,
    );
  }, [activeThemes, searchParams]);

  useEffect(() => {
    const onPopState = () => {
      const nextParam = new URLSearchParams(window.location.search).get("theme");
      if (nextParam && activeThemes.some((t) => t.id === nextParam)) {
        setSelectedThemeId(nextParam);
      }
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, [activeThemes]);

  const selectTheme = useCallback(
    (themeId: string, openResponsiveEvidence = false) => {
      setSelectedThemeId(themeId);
      if (typeof window !== "undefined") {
        const url = new URL(window.location.href);
        url.searchParams.set("theme", themeId);
        window.history.replaceState(null, "", url.toString());
      }
      if (openResponsiveEvidence) {
        if (viewportTier === "mobile") setMobileEvidenceOpen(true);
        else if (viewportTier === "tablet") setTabletDrawerOpen(true);
      }
    },
    [viewportTier],
  );

  const selectedTheme = useMemo(
    () => activeThemes.find((t) => t.id === selectedThemeId) ?? null,
    [activeThemes, selectedThemeId],
  );

  const splitTargetTheme = useMemo(
    () => activeThemes.find((t) => t.id === splitThemeId) ?? null,
    [activeThemes, splitThemeId],
  );

  const markBusy = (themeId: string, busy: boolean) => {
    if (busy) inFlightRef.current.add(themeId);
    else inFlightRef.current.delete(themeId);
    setInFlightThemeIds((prev) => ({ ...prev, [themeId]: busy }));
  };

  const handleMutationError = useCallback(
    async (err: unknown, previousSnapshot?: ReviewPayload) => {
      if (previousSnapshot) {
        await mutate(previousSnapshot, { revalidate: false });
      }
      if (err instanceof ApiClientError && err.code === "VERSION_CONFLICT") {
        await mutate();
        setToast({ message: COPY.review.conflictToast });
        setAnnouncement(COPY.review.conflictToast);
        return;
      }
      if (
        err instanceof ApiClientError &&
        (err.code === "RUN_NOT_FOUND" || err.code === "RUN_EXPIRED")
      ) {
        clearRunToken(runId);
        router.replace("/expired");
        return;
      }
      const msg = err instanceof ApiClientError ? err.message : "Could not save review decision.";
      setActionError(msg);
      if (err instanceof ApiClientError && err.code === "UNDECIDED_THEMES") {
        await mutate();
      }
    },
    [mutate, router, runId],
  );

  const handleDecision = useCallback(
    async (themeId: string, action: "approve" | "reject", note?: string) => {
      if (!token || !data || isLocked) return;
      if (inFlightRef.current.has(themeId)) return;
      const target = data.themes.find((t) => t.id === themeId);
      if (!target) return;

      const snapshot = data;
      const idemKey = createIdempotencyKey();
      setActionError(null);
      setRejectTargetId(null);
      markBusy(themeId, true);

      // Optimistic overlay per STATE_MANAGEMENT.md
      const optimisticThemes =
        action === "reject"
          ? data.themes.filter((t) => t.id !== themeId)
          : data.themes.map((t) =>
              t.id === themeId ? { ...t, status: "approved", version: t.version + 1 } : t,
            );
      const optimisticRejected =
        action === "reject"
          ? [
              ...data.rejected_themes,
              { id: target.id, title: target.title, version: target.version + 1 },
            ]
          : data.rejected_themes;
      await mutate(
        {
          ...data,
          themes: optimisticThemes,
          rejected_themes: optimisticRejected,
        },
        { revalidate: false },
      );

      try {
        const updated = await decideTheme(
          runId,
          token,
          themeId,
          { action, expected_version: target.version, note },
          idemKey,
        );
        await mutate();
        const msg = action === "approve" ? COPY.review.approvedToast : COPY.review.rejectedToast;
        setAnnouncement(`${msg}: ${target.title}`);
        if (action === "reject") {
          setMobileEvidenceOpen(false);
          setTabletDrawerOpen(false);
        }
        setToast({
          message: msg,
          undo: { kind: "decision", themeId, expectedVersion: updated.version },
        });
      } catch (err) {
        await handleMutationError(err, snapshot);
      } finally {
        markBusy(themeId, false);
      }
    },
    [data, handleMutationError, isLocked, mutate, runId, token],
  );

  const handleRename = useCallback(
    async (themeId: string, newTitle: string) => {
      if (!token || !data || isLocked) return;
      if (inFlightRef.current.has(themeId)) return;
      const target = data.themes.find((t) => t.id === themeId);
      if (!target) return;

      const snapshot = data;
      const idemKey = createIdempotencyKey();
      setActionError(null);
      markBusy(themeId, true);

      await mutate(
        {
          ...data,
          themes: data.themes.map((t) =>
            t.id === themeId ? { ...t, title: newTitle, version: t.version + 1 } : t,
          ),
        },
        { revalidate: false },
      );

      try {
        const updated = await renameTheme(
          runId,
          token,
          themeId,
          { title: newTitle, expected_version: target.version },
          idemKey,
        );
        await mutate();
        setAnnouncement(`${COPY.review.renamedToast}: ${newTitle}`);
        setToast({
          message: COPY.review.renamedToast,
          undo: {
            kind: "rename",
            themeId,
            expectedVersion: updated.version,
            previousTitle: target.title,
          },
        });
      } catch (err) {
        await handleMutationError(err, snapshot);
      } finally {
        markBusy(themeId, false);
      }
    },
    [data, handleMutationError, isLocked, mutate, runId, token],
  );

  const handleUndo = useCallback(async () => {
    if (!token || !toast?.undo || isLocked) return;
    const undoSpec = toast.undo;
    setToast(null);
    setActionError(null);
    markBusy(undoSpec.themeId, true);
    try {
      if (undoSpec.kind === "decision") {
        await decideTheme(runId, token, undoSpec.themeId, {
          action: "undo",
          expected_version: undoSpec.expectedVersion,
          note: "Undo from review gate toast",
        });
      } else {
        await renameTheme(runId, token, undoSpec.themeId, {
          title: undoSpec.previousTitle,
          expected_version: undoSpec.expectedVersion,
          note: "Undo rename",
        });
      }
      await mutate();
      setSelectedThemeId(undoSpec.themeId);
      setToast({ message: COPY.review.undoneToast });
      setAnnouncement(COPY.review.undoneToast);
    } catch (err) {
      await handleMutationError(err);
    } finally {
      markBusy(undoSpec.themeId, false);
    }
  }, [handleMutationError, isLocked, mutate, runId, toast, token]);

  const handleConfirmMerge = useCallback(
    async (themeIds: string[], newTitle: string) => {
      if (!token || !data || isLocked) return;
      const expectedVersions: Record<string, number> = {};
      for (const tid of themeIds) {
        const match = data.themes.find((t) => t.id === tid);
        if (match) expectedVersions[tid] = match.version;
      }
      setModalSubmitting(true);
      setActionError(null);
      try {
        const merged = await mergeThemes(runId, token, {
          theme_ids: themeIds,
          new_title: newTitle,
          expected_versions: expectedVersions,
        });
        setMergeModalIds(null);
        await mutate();
        selectTheme(merged.id);
        setToast({ message: COPY.review.mergedToast });
        setAnnouncement(`${COPY.review.mergedToast}: ${merged.title}`);
      } catch (err) {
        setMergeModalIds(null);
        await handleMutationError(err);
      } finally {
        setModalSubmitting(false);
      }
    },
    [data, handleMutationError, isLocked, mutate, runId, selectTheme, token],
  );

  const handleConfirmSplit = useCallback(
    async (groups: SplitGroupInput[]) => {
      if (!token || !data || !splitThemeId || isLocked) return;
      const target = data.themes.find((t) => t.id === splitThemeId);
      if (!target) return;
      setModalSubmitting(true);
      setActionError(null);
      try {
        const res = await splitTheme(runId, token, splitThemeId, {
          groups,
          expected_version: target.version,
        });
        setSplitThemeId(null);
        await mutate();
        if (res.themes.length > 0) {
          selectTheme(res.themes[0].id);
        }
        setToast({ message: COPY.review.splitToast });
        setAnnouncement(COPY.review.splitToast);
      } catch (err) {
        setSplitThemeId(null);
        await handleMutationError(err);
      } finally {
        setModalSubmitting(false);
      }
    },
    [data, handleMutationError, isLocked, mutate, runId, selectTheme, splitThemeId, token],
  );

  const handleLock = useCallback(async () => {
    if (!token || !data || isLocked || locking || undecidedCount > 0) return;
    setLocking(true);
    setActionError(null);
    try {
      await lockReview(runId, token, { expected_version: data.run.version });
      await mutate();
      setAnnouncement("Review locked. Opening brief.");
      router.push(`/runs/${encodeURIComponent(runId)}/brief`);
    } catch (err) {
      setLocking(false);
      await handleMutationError(err);
    }
  }, [data, handleMutationError, isLocked, locking, mutate, router, runId, token, undecidedCount]);

  // Global keyboard shortcuts: arrows, A, R, ? (disabled inside inputs and modals)
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      const activeEl = document.activeElement as HTMLElement | null;
      const tag = activeEl?.tagName;
      if (
        tag === "INPUT" ||
        tag === "TEXTAREA" ||
        tag === "SELECT" ||
        activeEl?.isContentEditable
      ) {
        return;
      }
      if (
        mergeModalIds !== null ||
        splitThemeId !== null ||
        mobileEvidenceOpen ||
        tabletDrawerOpen
      ) {
        return;
      }

      if (event.key === "?") {
        event.preventDefault();
        setShortcutsOpen((prev) => !prev);
        return;
      }
      if (shortcutsOpen || activeThemes.length === 0) return;

      const currentIdx = activeThemes.findIndex((t) => t.id === selectedThemeId);
      if (event.key === "ArrowDown") {
        event.preventDefault();
        const nextIdx = currentIdx < 0 ? 0 : Math.min(activeThemes.length - 1, currentIdx + 1);
        selectTheme(activeThemes[nextIdx].id);
        return;
      }
      if (event.key === "ArrowUp") {
        event.preventDefault();
        const prevIdx = currentIdx <= 0 ? 0 : currentIdx - 1;
        selectTheme(activeThemes[prevIdx].id);
        return;
      }
      if (isLocked || !selectedThemeId) return;
      if (event.key === "a" || event.key === "A") {
        event.preventDefault();
        const current = activeThemes.find((t) => t.id === selectedThemeId);
        if (current && current.status !== "approved") {
          void handleDecision(selectedThemeId, "approve");
        }
        return;
      }
      if (event.key === "r" || event.key === "R") {
        event.preventDefault();
        setRejectTargetId(selectedThemeId);
      }
    };

    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [
    activeThemes,
    handleDecision,
    isLocked,
    mergeModalIds,
    mobileEvidenceOpen,
    selectTheme,
    selectedThemeId,
    shortcutsOpen,
    splitThemeId,
    tabletDrawerOpen,
  ]);

  if (!tokenChecked || (isLoading && !data)) {
    return <ReviewSkeleton />;
  }

  const canLock =
    !isLocked && undecidedCount === 0 && (activeThemes.length > 0 || rejectedThemes.length > 0);
  const noThemesAtAll = data && activeThemes.length === 0 && rejectedThemes.length === 0;

  return (
    <AppShell
      wide
      headerAction={
        <Button
          variant="secondary"
          onClick={() => setShortcutsOpen(true)}
          aria-label="Keyboard shortcuts"
          className="px-3 text-xs"
        >
          <Keyboard className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
          <span>{COPY.review.shortcutsButton}</span>
        </Button>
      }
    >
      <div className="space-y-6">
        <p className="sr-only" aria-live="polite">
          {announcement}
        </p>

        {/* Sticky top review summary + Review Gate lock bar */}
        <div className="sticky top-0 z-20 flex flex-col gap-3 rounded-card border border-rule bg-surface px-4 py-3 shadow-subtle sm:flex-row sm:items-center sm:justify-between">
          <div className="space-y-0.5">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="font-serif text-2xl text-ink">{COPY.review.heading}</h1>
              {isLocked ? <Badge variant="verified" label="Locked" /> : null}
            </div>
            <p className="font-mono text-xs tabular-nums text-muted">
              {data?.run.total_interviewees ?? 0} interviewees &middot;{" "}
              {activeThemes.length + rejectedThemes.length} themes &middot; {undecidedCount}{" "}
              undecided
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Link
              href={`/runs/${encodeURIComponent(runId)}/audit`}
              className="inline-flex min-h-[40px] items-center justify-center rounded-button border border-rule bg-surface px-3 py-2 text-xs font-medium text-ink transition-colors duration-fast hover:bg-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
            >
              {COPY.brief.viewAuditLog}
            </Link>
            {isLocked ? (
              <Link
                href={`/runs/${encodeURIComponent(runId)}/brief`}
                className="inline-flex min-h-[40px] items-center justify-center rounded-button bg-accent px-4 py-2 text-sm font-medium text-surface transition-opacity duration-fast hover:opacity-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
              >
                {COPY.review.viewBriefButton}
              </Link>
            ) : (
              <Button
                variant="primary"
                disabled={!canLock || locking}
                onClick={() => void handleLock()}
                title={
                  undecidedCount > 0
                    ? `Decide ${undecidedCount} remaining theme(s) before locking`
                    : undefined
                }
              >
                <Lock className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
                <span>{locking ? COPY.review.lockingButton : COPY.review.lockButton}</span>
              </Button>
            )}
          </div>
        </div>

        {isLocked ? (
          <Banner variant="info" title={COPY.review.lockedBannerTitle}>
            {COPY.review.lockedBannerBody}
          </Banner>
        ) : null}

        {error && !data ? (
          <Banner
            variant="error"
            title="Could not load Review Gate"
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

        {data ? (
          <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
            {/* Left Column (40% desktop): Hypotheses + Themes list */}
            <div className="space-y-6">
              <HypothesisAuditSection hypotheses={data.hypotheses} />

              <section aria-labelledby="themes-list-heading" className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 id="themes-list-heading" className="font-serif text-lg text-ink">
                    {COPY.review.themesTitle} ({activeThemes.length})
                  </h2>
                  {!isLocked && activeThemes.length >= 2 ? (
                    <Button
                      variant="secondary"
                      onClick={() =>
                        setMergeModalIds(selectedThemeId ? [selectedThemeId] : [activeThemes[0].id])
                      }
                      className="px-3 text-xs"
                    >
                      {COPY.review.mergeStartMode}
                    </Button>
                  ) : null}
                </div>

                {noThemesAtAll ? (
                  <Card className="space-y-3 text-center">
                    <p className="font-serif text-base font-bold text-ink">
                      {COPY.review.emptyThemesTitle}
                    </p>
                    <p className="text-sm text-muted">{COPY.review.emptyThemesBody}</p>
                    <div className="pt-1">
                      <Link
                        href="/new"
                        className="inline-flex min-h-[40px] items-center justify-center rounded-button bg-accent px-4 py-2 text-sm font-medium text-surface"
                      >
                        {COPY.review.startOverCta}
                      </Link>
                    </div>
                  </Card>
                ) : activeThemes.length === 0 ? (
                  <Card className="space-y-2">
                    <p className="text-sm text-ink">
                      All active themes have been rejected. Lock review to continue or undo a recent
                      decision.
                    </p>
                  </Card>
                ) : (
                  <ul className="space-y-3" aria-label="Active themes">
                    {activeThemes.map((theme) => (
                      <li key={theme.id}>
                        <ThemeRow
                          theme={theme}
                          selected={theme.id === selectedThemeId}
                          readOnly={isLocked}
                          busy={Boolean(inFlightThemeIds[theme.id]) || locking}
                          rejectOpen={rejectTargetId === theme.id}
                          mergeMode={false}
                          mergeSelected={false}
                          onSelect={() => selectTheme(theme.id)}
                          onOpenEvidenceMobile={() => selectTheme(theme.id, true)}
                          onApprove={() => void handleDecision(theme.id, "approve")}
                          onOpenReject={() => setRejectTargetId(theme.id)}
                          onCancelReject={() => setRejectTargetId(null)}
                          onConfirmReject={(note) => void handleDecision(theme.id, "reject", note)}
                          onRename={(newTitle) => handleRename(theme.id, newTitle)}
                          onOpenSplit={() => setSplitThemeId(theme.id)}
                          onToggleMergeSelect={() => setMergeModalIds([theme.id])}
                        />
                      </li>
                    ))}
                  </ul>
                )}

                {rejectedThemes.length > 0 ? (
                  <details className="rounded-card border border-rule bg-surface px-4 py-3">
                    <summary className="cursor-pointer font-mono text-xs font-medium text-muted">
                      {COPY.review.rejectedSectionTitle} ({rejectedThemes.length})
                    </summary>
                    <ul className="mt-2.5 space-y-1.5 text-sm text-muted">
                      {rejectedThemes.map((rej) => (
                        <li key={rej.id} className="flex items-center justify-between gap-2">
                          <span className="truncate">{rej.title}</span>
                          <Badge variant="rejected" label="Rejected" />
                        </li>
                      ))}
                    </ul>
                  </details>
                ) : null}
              </section>
            </div>

            {/* Right Column (60% desktop): Evidence panel */}
            <aside aria-label="Evidence panel" className="hidden lg:sticky lg:top-24 lg:block">
              <EvidencePanel theme={selectedTheme} unverified={data.unverified} />
            </aside>
          </div>
        ) : null}
      </div>

      {/* Tablet (<1024px & >=640px): right slide-over drawer */}
      {data && viewportTier === "tablet" ? (
        <Modal
          open={tabletDrawerOpen}
          onClose={() => setTabletDrawerOpen(false)}
          placement="right"
          title={selectedTheme?.title ?? COPY.review.tabEvidence}
        >
          <EvidencePanel theme={selectedTheme} unverified={data.unverified} />
        </Modal>
      ) : null}

      {/* Mobile (<640px): full-screen evidence view with sticky action bar (E27) */}
      {data && viewportTier === "mobile" && mobileEvidenceOpen ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={selectedTheme?.title ?? COPY.review.tabEvidence}
          className="fixed inset-0 z-40 flex flex-col bg-paper"
        >
          <div className="flex items-center justify-between gap-3 border-b border-rule bg-surface px-4 py-3">
            <Button
              variant="secondary"
              onClick={() => setMobileEvidenceOpen(false)}
              className="px-3 text-xs"
            >
              <ArrowLeft className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
              <span>{COPY.review.backToThemesMobile}</span>
            </Button>
            {selectedTheme ? (
              <Badge
                variant={selectedTheme.status === "approved" ? "verified" : "proposed"}
                label={selectedTheme.status === "approved" ? "Approved" : "Proposed"}
              />
            ) : null}
          </div>

          <div className="flex-1 overflow-y-auto p-4">
            <EvidencePanel theme={selectedTheme} unverified={data.unverified} />
          </div>

          {selectedTheme && !isLocked ? (
            <div className="flex items-center gap-3 border-t border-rule bg-surface p-4 shadow-subtle">
              <Button
                variant="approve-outline"
                disabled={
                  Boolean(inFlightThemeIds[selectedTheme.id]) || selectedTheme.status === "approved"
                }
                onClick={() => void handleDecision(selectedTheme.id, "approve")}
                className="flex-1"
              >
                <Check className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
                <span>{COPY.review.approveAction}</span>
              </Button>
              <Button
                variant="danger-outline"
                disabled={Boolean(inFlightThemeIds[selectedTheme.id])}
                onClick={() => {
                  setMobileEvidenceOpen(false);
                  setRejectTargetId(selectedTheme.id);
                }}
                className="flex-1"
              >
                <X className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
                <span>{COPY.review.rejectAction}</span>
              </Button>
            </div>
          ) : null}
        </div>
      ) : null}

      <MergeThemesModal
        open={mergeModalIds !== null}
        themes={activeThemes}
        initialSelectedIds={mergeModalIds ?? []}
        submitting={modalSubmitting}
        onClose={() => setMergeModalIds(null)}
        onConfirm={handleConfirmMerge}
      />

      <SplitThemeDrawer
        open={splitThemeId !== null}
        theme={splitTargetTheme}
        submitting={modalSubmitting}
        onClose={() => setSplitThemeId(null)}
        onConfirm={handleConfirmSplit}
      />

      <ShortcutsModal open={shortcutsOpen} onClose={() => setShortcutsOpen(false)} />

      <Toast
        message={toast?.message ?? null}
        actionLabel={toast?.undo && !isLocked ? COPY.review.undoAction : undefined}
        onAction={toast?.undo && !isLocked ? () => void handleUndo() : undefined}
        onDismiss={() => setToast(null)}
        durationMs={8000}
        aboveStickyBar={viewportTier === "mobile" && mobileEvidenceOpen}
      />
    </AppShell>
  );
}

export default function ReviewGatePage() {
  return (
    <Suspense fallback={<ReviewSkeleton />}>
      <ReviewGateContent />
    </Suspense>
  );
}
