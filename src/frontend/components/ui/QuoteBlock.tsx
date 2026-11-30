import { Button } from "./Button";

export interface QuoteBlockProps {
  participantId: string;
  quote: string;
  onJumpToContext?: () => void;
  contextLabel?: string;
  className?: string;
}

export function QuoteBlock({
  participantId,
  quote,
  onJumpToContext,
  contextLabel = "Jump to context",
  className = "",
}: QuoteBlockProps) {
  return (
    <figure className={["rounded-card border border-rule bg-surface p-4", className].join(" ")}>
      <div className="mb-2 flex items-center justify-between gap-2">
        <span className="inline-block rounded-button border border-rule bg-paper px-2 py-0.5 font-mono text-xs font-medium text-ink">
          {participantId}
        </span>
        {onJumpToContext ? (
          <Button
            variant="secondary"
            className="min-h-[40px] px-3 py-1 text-xs"
            onClick={onJumpToContext}
          >
            {contextLabel}
          </Button>
        ) : null}
      </div>
      <blockquote className="rounded-button bg-highlight px-3 py-2 font-serif italic leading-relaxed text-ink">
        &ldquo;{quote}&rdquo;
      </blockquote>
    </figure>
  );
}
