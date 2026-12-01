import { Button } from "./Button";

export interface QuoteBlockProps {
  participantId: string;
  quote: string;
  onJumpToContext?: () => void;
  contextLabel?: string;
  context?: string | null;
  contextExpanded?: boolean;
  hideParticipantTag?: boolean;
  metaLabel?: string;
  className?: string;
}

function splitContextAroundQuote(
  context: string,
  quote: string,
): { before: string; match: string; after: string } | null {
  if (!context || !quote) return null;
  const exactIdx = context.indexOf(quote);
  if (exactIdx >= 0) {
    return {
      before: context.slice(0, exactIdx),
      match: context.slice(exactIdx, exactIdx + quote.length),
      after: context.slice(exactIdx + quote.length),
    };
  }
  const lowerIdx = context.toLowerCase().indexOf(quote.toLowerCase());
  if (lowerIdx >= 0) {
    return {
      before: context.slice(0, lowerIdx),
      match: context.slice(lowerIdx, lowerIdx + quote.length),
      after: context.slice(lowerIdx + quote.length),
    };
  }
  return null;
}

export function QuoteBlock({
  participantId,
  quote,
  onJumpToContext,
  contextLabel = "Jump to context",
  context,
  contextExpanded = false,
  hideParticipantTag = false,
  metaLabel,
  className = "",
}: QuoteBlockProps) {
  const highlighted = contextExpanded && context ? splitContextAroundQuote(context, quote) : null;
  const radiusClass = /\brounded-/.test(className) ? "" : "rounded-card";

  return (
    <figure className={[radiusClass, "border border-rule bg-surface p-4", className].join(" ")}>
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          {!hideParticipantTag ? (
            <span className="inline-block rounded-button border border-rule bg-paper px-2 py-0.5 font-mono text-xs font-medium text-ink">
              {participantId}
            </span>
          ) : null}
          {metaLabel ? (
            <span className="rounded-button border border-rule bg-paper px-2 py-0.5 font-mono text-xs text-muted">
              {metaLabel}
            </span>
          ) : null}
        </div>
        {onJumpToContext ? (
          <Button
            variant="secondary"
            className="min-h-[40px] px-3 py-1 text-xs"
            onClick={onJumpToContext}
            aria-expanded={contextExpanded}
          >
            {contextLabel}
          </Button>
        ) : null}
      </div>
      <blockquote className="rounded-button bg-highlight px-3 py-2 font-serif italic leading-relaxed text-ink">
        &ldquo;{quote}&rdquo;
      </blockquote>
      {contextExpanded && context ? (
        <div className="mt-3 rounded-button border border-rule bg-paper p-3 text-xs leading-relaxed text-ink">
          <p className="mb-1.5 font-mono text-xs text-muted">Transcript context (±300 chars)</p>
          <p className="whitespace-pre-wrap break-words">
            {highlighted ? (
              <>
                {highlighted.before}
                <mark className="rounded-sm bg-highlight px-0.5 font-medium text-ink">
                  {highlighted.match}
                </mark>
                {highlighted.after}
              </>
            ) : (
              context
            )}
          </p>
        </div>
      ) : null}
    </figure>
  );
}
