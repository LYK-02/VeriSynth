"use client";

import { useState } from "react";
import { AlertTriangle, FileText } from "lucide-react";
import { Badge, Banner, Card, CountBar, QuoteBlock } from "@/components/ui";
import { COPY } from "@/lib/copy";
import type { ReviewClaim, ReviewTheme, UnverifiedClaim } from "@/lib/types";

export interface EvidencePanelProps {
  theme: ReviewTheme | null;
  unverified: UnverifiedClaim[];
}

function groupClaimsByParticipant(claims: ReviewClaim[]): Array<[string, ReviewClaim[]]> {
  const map = new Map<string, ReviewClaim[]>();
  for (const claim of claims) {
    const existing = map.get(claim.participant_id);
    if (existing) {
      existing.push(claim);
    } else {
      map.set(claim.participant_id, [claim]);
    }
  }
  return Array.from(map.entries());
}

export function EvidencePanel({ theme, unverified }: EvidencePanelProps) {
  const [activeTab, setActiveTab] = useState<"evidence" | "unverified">("evidence");
  const [expandedClaimIds, setExpandedClaimIds] = useState<Record<string, boolean>>({});

  const toggleContext = (claimId: string) => {
    setExpandedClaimIds((prev) => ({ ...prev, [claimId]: !prev[claimId] }));
  };

  const participantGroups = theme ? groupClaimsByParticipant(theme.claims) : [];

  return (
    <Card className="space-y-4">
      <div
        role="tablist"
        aria-label="Evidence panel view"
        className="flex flex-wrap items-center gap-2 border-b border-rule pb-3"
      >
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "evidence"}
          onClick={() => setActiveTab("evidence")}
          className={[
            "inline-flex min-h-[40px] items-center gap-1.5 rounded-button border px-2.5 py-1.5 text-xs font-medium transition-colors duration-fast sm:px-3 sm:text-sm",
            "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent",
            activeTab === "evidence"
              ? "border-accent bg-accent text-surface"
              : "border-rule bg-surface text-ink hover:bg-paper",
          ].join(" ")}
        >
          <FileText className="h-4 w-4 shrink-0" strokeWidth={1.5} aria-hidden="true" />
          <span>{COPY.review.tabEvidence}</span>
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "unverified"}
          onClick={() => setActiveTab("unverified")}
          className={[
            "inline-flex min-h-[40px] items-center gap-1.5 rounded-button border px-2.5 py-1.5 text-xs font-medium transition-colors duration-fast sm:px-3 sm:text-sm",
            "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent",
            activeTab === "unverified"
              ? "border-accent bg-accent text-surface"
              : "border-rule bg-surface text-ink hover:bg-paper",
          ].join(" ")}
        >
          <AlertTriangle className="h-4 w-4 shrink-0" strokeWidth={1.5} aria-hidden="true" />
          <span>
            {COPY.review.tabUnverified} ({unverified.length})
          </span>
        </button>
      </div>

      {activeTab === "evidence" ? (
        !theme ? (
          <p className="rounded-card border border-rule bg-paper px-4 py-6 text-center text-sm text-muted">
            {COPY.review.emptyEvidence}
          </p>
        ) : (
          <div className="space-y-5">
            <header className="space-y-2 border-b border-rule pb-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-serif text-xl text-ink">{theme.title}</h2>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge
                    variant={theme.status === "approved" ? "verified" : "proposed"}
                    label={theme.status === "approved" ? "Approved" : "Proposed"}
                  />
                  {theme.weak ? <Badge variant="weak" label="Weak signal" /> : null}
                </div>
              </div>
              {theme.description ? <p className="text-sm text-muted">{theme.description}</p> : null}
              <CountBar
                unique={theme.unique_participants}
                total={theme.total_interviewees}
                weak={theme.weak}
              />
            </header>

            {participantGroups.length === 0 ? (
              <p className="rounded-card border border-rule bg-paper px-4 py-4 text-sm text-muted">
                No verified quotes attached to this theme.
              </p>
            ) : (
              <div className="space-y-4">
                {participantGroups.map(([participantId, claims]) => (
                  <section
                    key={participantId}
                    aria-label={`Participant ${participantId} evidence`}
                    className="space-y-2.5 rounded-card border border-rule bg-paper p-3.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="rounded-button border border-rule bg-surface px-2.5 py-0.5 font-mono text-xs font-medium text-ink">
                        {participantId}
                      </span>
                      <span className="font-mono text-xs text-muted">
                        Verified participant quote
                      </span>
                    </div>

                    <div className="space-y-3">
                      {claims.map((claim) => {
                        const isExpanded = Boolean(expandedClaimIds[claim.id]);
                        return (
                          <div key={claim.id} className="space-y-1.5">
                            {claim.summary ? (
                              <p className="text-sm font-medium text-ink">{claim.summary}</p>
                            ) : null}
                            <QuoteBlock
                              participantId={claim.participant_id}
                              hideParticipantTag
                              metaLabel={claim.type}
                              quote={claim.quote}
                              context={claim.context}
                              contextExpanded={isExpanded}
                              contextLabel={
                                isExpanded ? COPY.review.hideContext : COPY.review.jumpToContext
                              }
                              onJumpToContext={() => toggleContext(claim.id)}
                            />
                          </div>
                        );
                      })}
                    </div>
                  </section>
                ))}
              </div>
            )}
          </div>
        )
      ) : (
        <div className="space-y-4">
          <Banner variant="warning" title={COPY.review.tabUnverified}>
            {COPY.review.unverifiedNote}
          </Banner>

          {unverified.length === 0 ? (
            <p className="rounded-card border border-rule bg-paper px-4 py-6 text-center text-sm text-muted">
              {COPY.review.emptyUnverified}
            </p>
          ) : (
            <ul className="space-y-3" aria-label="Unverified claims">
              {unverified.map((item) => (
                <li
                  key={item.id}
                  className="space-y-2 rounded-card border border-rule bg-paper p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-button border border-rule bg-surface px-2 py-0.5 font-mono text-xs font-medium text-ink">
                        {item.participant_id}
                      </span>
                      <span className="rounded-button border border-rule bg-surface px-2 py-0.5 font-mono text-xs text-muted">
                        {item.type}
                      </span>
                    </div>
                    <Badge variant="rejected" label={item.reason} />
                  </div>
                  {item.summary ? <p className="text-sm text-ink">{item.summary}</p> : null}
                  <blockquote className="rounded-button border border-rule bg-surface px-3 py-2 font-serif italic text-sm text-muted">
                    &ldquo;{item.quote}&rdquo;
                  </blockquote>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </Card>
  );
}
