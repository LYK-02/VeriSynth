export interface CountBarProps {
  unique: number;
  total: number;
  weak?: boolean;
  className?: string;
}

export function CountBar({ unique, total, weak = false, className = "" }: CountBarProps) {
  const safeTotal = Math.max(0, total);
  const clampedUnique = Math.max(0, Math.min(unique, safeTotal));
  const fillClass = weak ? "bg-weak" : "bg-verified";

  return (
    <div className={["flex flex-col gap-1.5", className].join(" ")}>
      <div
        role="img"
        aria-label={`${clampedUnique} of ${safeTotal} interviewees`}
        className="flex gap-1"
      >
        {safeTotal === 0 ? (
          <span className="h-2 w-full rounded-sm bg-rule" />
        ) : (
          Array.from({ length: safeTotal }).map((_, idx) => (
            <span
              key={idx}
              className={[
                "h-2 flex-1 rounded-sm border border-rule/60",
                idx < clampedUnique ? fillClass : "bg-paper",
              ].join(" ")}
            />
          ))
        )}
      </div>
      <span className="font-mono text-xs text-muted">
        {clampedUnique} / {safeTotal} interviewees
      </span>
    </div>
  );
}
