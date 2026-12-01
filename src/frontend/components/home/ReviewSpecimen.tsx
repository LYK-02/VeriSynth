import { Lock } from "lucide-react";
import { Badge, Card, CountBar, QuoteBlock } from "@/components/ui";
import { COPY } from "@/lib/copy";

export function ReviewSpecimen() {
  const s = COPY.home.specimen;

  return (
    <Card aria-label={s.ariaLabel} className="space-y-4 border-rule bg-surface p-5 shadow-subtle">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-rule pb-3">
        <span className="font-mono text-xs font-medium text-ink">{s.label}</span>
        <span className="font-mono text-xs tabular-nums text-muted">{s.meta}</span>
      </div>

      {/* Hypothesis audit sample (H2 contradicted despite 3 polite false signals) */}
      <div className="rounded-button border border-rule bg-paper p-3.5">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0 flex-1 space-y-1">
            <span className="font-mono text-xs font-medium text-muted">{s.hypothesisId}</span>
            <p className="text-sm font-medium leading-snug text-ink">{s.hypothesisText}</p>
          </div>
          <Badge variant="rejected" label={s.hypothesisVerdictLabel} />
        </div>
        <p className="mt-2 font-mono text-xs tabular-nums text-muted">{s.hypothesisBreakdown}</p>
      </div>

      {/* Approved strong theme sample (7 / 11) with highlighted verbatim P01 quote */}
      <div className="space-y-3 rounded-button border border-rule bg-surface p-3.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="font-serif text-base font-bold text-ink">{s.strongThemeTitle}</p>
          <Badge variant="verified" label={s.strongThemeStatusLabel} />
        </div>
        <CountBar unique={7} total={11} />
        <QuoteBlock
          participantId={s.quoteParticipantId}
          metaLabel={s.quoteMetaLabel}
          quote={s.quoteText}
          className="rounded-button border-rule bg-paper p-3"
        />
      </div>

      {/* Proposed weak-signal theme sample (2 / 11 < 30%) */}
      <div className="space-y-2 rounded-button border border-rule bg-surface p-3.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="font-serif text-base font-bold text-ink">{s.weakThemeTitle}</p>
          <div className="flex flex-wrap items-center gap-1.5">
            <Badge variant="proposed" label={s.weakThemeStatusLabel} />
            <Badge variant="weak" />
          </div>
        </div>
        <CountBar unique={2} total={11} weak />
      </div>

      <div className="flex items-center gap-2 border-t border-rule pt-3 text-xs text-muted">
        <Lock className="h-4 w-4 shrink-0 text-accent" strokeWidth={1.5} aria-hidden="true" />
        <span className="font-mono">{s.gateFooterNote}</span>
      </div>
    </Card>
  );
}
