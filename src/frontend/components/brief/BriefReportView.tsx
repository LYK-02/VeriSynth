"use client";

import { Badge, Banner, Card, CountBar, type BadgeVariant } from "@/components/ui";
import { COPY } from "@/lib/copy";
import type { DecisionBriefPayload } from "@/lib/types";

export interface BriefReportViewProps {
  brief: DecisionBriefPayload;
}

const VERDICT_BADGE_MAP: Record<string, { variant: BadgeVariant; label: string }> = {
  supported: { variant: "verified", label: "Supported" },
  contradicted: { variant: "rejected", label: "Contradicted" },
  mixed: { variant: "weak", label: "Mixed" },
  insufficient: { variant: "proposed", label: "Insufficient" },
};

const GENERATED_BY_BADGE: Record<string, { variant: BadgeVariant; label: string }> = {
  llm_verified: { variant: "verified", label: "Quotes & counts verified" },
  llm_partial_template: { variant: "weak", label: "Partial template fallback" },
  template: { variant: "proposed", label: "Deterministic template" },
};

function formatTimestamp(iso: string | null | undefined): string {
  if (!iso) return "Not recorded";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function formatPercent(decimal: number): string {
  return `${Math.round(decimal * 100)}%`;
}

export function BriefReportView({ brief }: BriefReportViewProps) {
  const modeBadge = GENERATED_BY_BADGE[brief.generated_by] ?? {
    variant: "proposed" as const,
    label: brief.generated_by,
  };
  const { run_facts: facts, contradictions_and_weak_signals: contradictions, method_note } = brief;
  const thresholds = method_note.thresholds;

  return (
    <div className="space-y-6">
      {brief.generated_by !== "llm_verified" ? (
        <div className="print:hidden">
          <Banner variant="info" title="Template fallback active">
            {COPY.brief.templateNotice}
          </Banner>
        </div>
      ) : null}

      {/* Run facts */}
      <Card as="section" className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-rule pb-3">
          <h2 className="font-serif text-lg text-ink">{COPY.brief.runFactsTitle}</h2>
          <Badge variant={modeBadge.variant} label={modeBadge.label} />
        </div>

        <dl className="grid grid-cols-1 gap-4 text-sm sm:grid-cols-2 lg:grid-cols-4">
          <div className="space-y-1">
            <dt className="text-xs font-medium text-muted">Ready interviews</dt>
            <dd className="font-mono text-sm font-medium tabular-nums text-ink">
              {facts.ready_interviews}
            </dd>
          </div>
          <div className="space-y-1">
            <dt className="text-xs font-medium text-muted">Excluded (&lt;150 words)</dt>
            <dd className="font-mono text-sm tabular-nums text-ink">
              {facts.too_short_interviews.length > 0
                ? facts.too_short_interviews
                    .map((iv) => `${iv.participant_id} (${iv.word_count}w)`)
                    .join(", ")
                : "None"}
            </dd>
          </div>
          <div className="space-y-1">
            <dt className="text-xs font-medium text-muted">Locked</dt>
            <dd className="font-mono text-sm tabular-nums text-ink">
              {formatTimestamp(facts.locked_at)}
            </dd>
          </div>
          <div className="space-y-1">
            <dt className="text-xs font-medium text-muted">Generated</dt>
            <dd className="font-mono text-sm tabular-nums text-ink">
              {formatTimestamp(brief.generated_at)}
            </dd>
          </div>
        </dl>

        <div className="border-t border-rule pt-3 text-xs text-muted">
          <span className="font-medium text-ink">Models used: </span>
          {facts.models_used.length > 0 ? (
            <span className="font-mono tabular-nums">
              {facts.models_used
                .map(
                  (m) =>
                    `${m.provider}: ${m.model} (${m.calls} calls, ${m.prompt_tokens + m.completion_tokens} tok)`,
                )
                .join(" · ")}
            </span>
          ) : (
            <span className="font-mono">None (deterministic template)</span>
          )}
        </div>
      </Card>

      {/* Executive summary */}
      <Card as="section" className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-serif text-lg text-ink">{COPY.brief.executiveSummaryTitle}</h2>
          {brief.verification_report.executive_summary_source === "llm_regenerated" ? (
            <span className="font-mono text-xs text-muted">Regenerated &amp; verified</span>
          ) : null}
        </div>
        <p className="text-base leading-relaxed text-ink">{brief.executive_summary}</p>
      </Card>

      {/* Hypothesis verdicts */}
      <section aria-labelledby="brief-hypotheses-heading" className="space-y-3">
        <h2 id="brief-hypotheses-heading" className="font-serif text-xl text-ink">
          {COPY.brief.hypothesesTitle}
        </h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {brief.hypotheses.map((hyp) => {
            const badgeCfg = VERDICT_BADGE_MAP[hyp.verdict] ?? {
              variant: "proposed" as const,
              label: hyp.verdict,
            };
            return (
              <Card
                key={hyp.hypothesis_id ?? hyp.id ?? hyp.idx}
                as="article"
                className="space-y-2.5 p-5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs font-medium text-muted">H{hyp.idx}</span>
                  <Badge variant={badgeCfg.variant} label={badgeCfg.label} />
                </div>
                <p className="text-sm font-medium leading-snug text-ink">{hyp.text}</p>
                <p className="font-mono text-xs tabular-nums text-muted">
                  support {hyp.support} &middot; contradict {hyp.contradict} &middot; soft{" "}
                  {hyp.soft} &middot; mixed {hyp.mixed} of {hyp.total}
                </p>
              </Card>
            );
          })}
        </div>
      </section>

      {/* Approved themes */}
      <section aria-labelledby="brief-themes-heading" className="space-y-4">
        <h2 id="brief-themes-heading" className="font-serif text-xl text-ink">
          {COPY.brief.approvedThemesTitle} ({brief.approved_themes.length})
        </h2>

        {brief.approved_themes.length === 0 ? (
          <Card>
            <p className="text-sm text-muted">{COPY.brief.noApprovedThemes}</p>
          </Card>
        ) : (
          <div className="space-y-4">
            {brief.approved_themes.map((theme) => (
              <Card key={theme.id} as="article" className="space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1">
                    <h3 className="font-serif text-lg text-ink">{theme.title}</h3>
                    {theme.description ? (
                      <p className="text-sm text-muted">{theme.description}</p>
                    ) : null}
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-medium tabular-nums text-ink">
                      {theme.share_percent}%
                    </span>
                    <Badge
                      variant={theme.weak ? "weak" : "verified"}
                      label={theme.weak ? "Weak signal" : "Verified"}
                    />
                  </div>
                </div>

                <CountBar
                  unique={theme.unique_participants}
                  total={theme.total_interviewees}
                  weak={theme.weak}
                />

                {theme.narrative ? (
                  <p className="text-sm leading-relaxed text-ink">{theme.narrative}</p>
                ) : null}

                {theme.quotes.length > 0 ? (
                  <div className="space-y-2.5 border-t border-rule pt-3">
                    {theme.quotes.map((q, qIdx) => (
                      <figure key={q.id} className="rounded-card border border-rule bg-paper p-3.5">
                        <blockquote className="rounded-button bg-highlight px-2.5 py-1.5 font-serif text-sm italic leading-relaxed text-ink print:border-l-2 print:border-ink print:pl-3">
                          &ldquo;{q.quote}&rdquo;
                          <sup className="ml-1 font-mono text-xs not-italic text-ink">
                            [{qIdx + 1}]
                          </sup>
                        </blockquote>
                        <figcaption className="mt-1.5 flex flex-wrap items-center gap-2 font-mono text-xs tabular-nums text-muted">
                          <span className="font-medium text-ink">
                            [{qIdx + 1}] {q.participant_id}
                          </span>
                          <span>&middot;</span>
                          <span>{q.claim_type}</span>
                        </figcaption>
                      </figure>
                    ))}
                  </div>
                ) : null}
              </Card>
            ))}
          </div>
        )}
      </section>

      {/* Contradictions & weak signals */}
      <Card as="section" className="space-y-3">
        <h2 className="font-serif text-lg text-ink">{COPY.brief.contradictionsTitle}</h2>
        <p className="text-sm leading-relaxed text-ink">{contradictions.summary}</p>
        {contradictions.weak_themes.length > 0 ? (
          <ul className="space-y-1.5 border-t border-rule pt-3 text-sm text-ink">
            {contradictions.weak_themes.map((weak) => (
              <li key={weak.id} className="flex flex-wrap items-center justify-between gap-2">
                <span>{weak.title}</span>
                <span className="font-mono text-xs tabular-nums text-muted">
                  {weak.unique_participants} / {weak.total_interviewees} ({weak.share_percent}%)
                </span>
              </li>
            ))}
          </ul>
        ) : null}
      </Card>

      {/* Rejected by founder appendix (title + reason only) */}
      <Card as="section" className="space-y-3">
        <h2 className="font-serif text-lg text-ink">{COPY.brief.rejectedAppendixTitle}</h2>
        {brief.rejected_appendix.length === 0 ? (
          <p className="text-sm text-muted">{COPY.brief.noRejectedThemes}</p>
        ) : (
          <ul className="divide-y divide-rule text-sm">
            {brief.rejected_appendix.map((rej) => (
              <li
                key={rej.id}
                className="flex flex-col gap-1 py-2.5 first:pt-0 last:pb-0 sm:flex-row sm:items-baseline sm:justify-between sm:gap-4"
              >
                <span className="font-medium text-ink">{rej.title}</span>
                <span className="text-xs text-muted">{rej.reason ?? COPY.brief.noReasonNoted}</span>
              </li>
            ))}
          </ul>
        )}
      </Card>

      {/* How this was verified */}
      <Card as="section" className="space-y-3 bg-paper">
        <h2 className="font-serif text-lg text-ink">{COPY.brief.methodNoteTitle}</h2>
        <p className="text-sm leading-relaxed text-ink">{method_note.text}</p>
        <dl className="grid grid-cols-2 gap-3 border-t border-rule pt-3 font-mono text-xs tabular-nums text-muted sm:grid-cols-4">
          <div>
            <dt>Weak signal</dt>
            <dd className="text-ink">&lt; {formatPercent(thresholds.weak_signal_share_lt)}</dd>
          </div>
          <div>
            <dt>Supported</dt>
            <dd className="text-ink">
              &ge; {formatPercent(thresholds.hypothesis_supported_min_support)}, C &lt;{" "}
              {formatPercent(thresholds.hypothesis_supported_max_contradict)}
            </dd>
          </div>
          <div>
            <dt>Contradicted</dt>
            <dd className="text-ink">
              &ge; {formatPercent(thresholds.hypothesis_contradicted_min_contradict)} &amp; C &gt; S
            </dd>
          </div>
          <div>
            <dt>Quote / ready min</dt>
            <dd className="text-ink">
              {thresholds.quote_min_words}-{thresholds.quote_max_words}w /{" "}
              {thresholds.min_interview_words}w
            </dd>
          </div>
        </dl>
      </Card>
    </div>
  );
}
