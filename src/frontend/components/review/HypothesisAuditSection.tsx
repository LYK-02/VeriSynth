"use client";

import { useState } from "react";
import { HelpCircle } from "lucide-react";
import { Badge, Button, Card, Modal, type BadgeVariant } from "@/components/ui";
import { COPY } from "@/lib/copy";
import type { HypothesisAudit } from "@/lib/types";

export interface HypothesisAuditSectionProps {
  hypotheses: HypothesisAudit[];
}

const VERDICT_BADGE_MAP: Record<string, { variant: BadgeVariant; label: string }> = {
  supported: { variant: "verified", label: "Supported" },
  contradicted: { variant: "rejected", label: "Contradicted" },
  mixed: { variant: "weak", label: "Mixed" },
  insufficient: { variant: "proposed", label: "Insufficient" },
};

export function HypothesisAuditSection({ hypotheses }: HypothesisAuditSectionProps) {
  const [howOpen, setHowOpen] = useState(false);

  return (
    <section aria-labelledby="hypothesis-audit-heading" className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="hypothesis-audit-heading" className="font-serif text-lg text-ink">
          {COPY.review.hypothesesTitle}
        </h2>
        <button
          type="button"
          onClick={() => setHowOpen(true)}
          className="inline-flex min-h-[40px] items-center gap-1.5 rounded-button px-2 text-xs font-medium text-accent underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
        >
          <HelpCircle className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
          <span>{COPY.review.howComputedButton}</span>
        </button>
      </div>

      <div className="space-y-2.5">
        {hypotheses.map((hyp) => {
          const badgeCfg = VERDICT_BADGE_MAP[hyp.verdict] ?? {
            variant: "proposed" as const,
            label: hyp.verdict,
          };

          return (
            <Card key={hyp.id} as="article" className="space-y-2.5 p-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <span className="font-mono text-xs font-medium text-muted">H{hyp.idx + 1}</span>
                <Badge variant={badgeCfg.variant} label={badgeCfg.label} />
              </div>
              <p className="text-sm font-medium leading-snug text-ink">{hyp.text}</p>
              <p className="font-mono text-xs tabular-nums text-muted">
                support {hyp.support} &middot; contradict {hyp.contradict} &middot; soft {hyp.soft}{" "}
                of {hyp.total}
              </p>
            </Card>
          );
        })}
      </div>

      <Modal
        open={howOpen}
        onClose={() => setHowOpen(false)}
        title={COPY.review.howComputedTitle}
        footer={
          <Button variant="primary" onClick={() => setHowOpen(false)}>
            Close
          </Button>
        }
      >
        <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-ink">
          {COPY.review.howComputedRules.map((rule) => (
            <li key={rule}>{rule}</li>
          ))}
        </ul>
      </Modal>
    </section>
  );
}
