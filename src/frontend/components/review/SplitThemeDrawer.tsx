"use client";

import { useEffect, useState } from "react";
import { GripVertical, Plus, Trash2 } from "lucide-react";
import { Button, Modal } from "@/components/ui";
import { COPY } from "@/lib/copy";
import type { ReviewClaim, ReviewTheme, SplitGroupInput } from "@/lib/types";
import { MAX_THEME_TITLE_CHARS, MIN_THEME_TITLE_CHARS } from "@/lib/validation";

interface LocalSplitGroup {
  localId: string;
  title: string;
  claimIds: string[];
}

export interface SplitThemeDrawerProps {
  open: boolean;
  theme: ReviewTheme | null;
  submitting: boolean;
  onClose: () => void;
  onConfirm: (groups: SplitGroupInput[]) => Promise<void> | void;
}

function buildInitialGroups(theme: ReviewTheme): LocalSplitGroup[] {
  const claims = theme.claims;
  const mid = Math.max(1, Math.ceil(claims.length / 2));
  const prefix = theme.title.slice(0, 68);
  return [
    {
      localId: "group-1",
      title: `${prefix} (Part 1)`.slice(0, MAX_THEME_TITLE_CHARS),
      claimIds: claims.slice(0, mid).map((c) => c.id),
    },
    {
      localId: "group-2",
      title: `${prefix} (Part 2)`.slice(0, MAX_THEME_TITLE_CHARS),
      claimIds: claims.slice(mid).map((c) => c.id),
    },
  ];
}

export function SplitThemeDrawer({
  open,
  theme,
  submitting,
  onClose,
  onConfirm,
}: SplitThemeDrawerProps) {
  const [groups, setGroups] = useState<LocalSplitGroup[]>([]);
  const [draggedClaimId, setDraggedClaimId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !theme) return;
    setGroups(buildInitialGroups(theme));
    setDraggedClaimId(null);
    setErrorMsg(null);
  }, [open, theme]);

  if (!theme) return null;

  const claimsById = new Map<string, ReviewClaim>(theme.claims.map((c) => [c.id, c]));

  const moveClaimToGroup = (claimId: string, targetGroupId: string) => {
    setGroups((prev) =>
      prev.map((group) => {
        const filtered = group.claimIds.filter((id) => id !== claimId);
        if (group.localId === targetGroupId) {
          return { ...group, claimIds: [...filtered, claimId] };
        }
        return { ...group, claimIds: filtered };
      }),
    );
  };

  const handleAddGroup = () => {
    const nextNum = groups.length + 1;
    setGroups((prev) => [
      ...prev,
      {
        localId: `group-${Date.now()}-${nextNum}`,
        title: `${theme.title.slice(0, 66)} (Part ${nextNum})`.slice(0, MAX_THEME_TITLE_CHARS),
        claimIds: [],
      },
    ]);
  };

  const handleRemoveGroup = (groupId: string) => {
    if (groups.length <= 2) return;
    const removed = groups.find((g) => g.localId === groupId);
    const remaining = groups.filter((g) => g.localId !== groupId);
    if (removed && removed.claimIds.length > 0 && remaining.length > 0) {
      remaining[0] = {
        ...remaining[0],
        claimIds: [...remaining[0].claimIds, ...removed.claimIds],
      };
    }
    setGroups(remaining);
  };

  const handleSubmit = async () => {
    const cleaned: SplitGroupInput[] = [];
    for (const g of groups) {
      const title = g.title.trim().replace(/\s+/g, " ");
      if (title.length < MIN_THEME_TITLE_CHARS || title.length > MAX_THEME_TITLE_CHARS) {
        setErrorMsg(
          `Every group title must be ${MIN_THEME_TITLE_CHARS}-${MAX_THEME_TITLE_CHARS} characters.`,
        );
        return;
      }
      if (g.claimIds.length === 0) {
        setErrorMsg("Each split group must include at least 1 quote.");
        return;
      }
      cleaned.push({ title, claim_ids: g.claimIds });
    }
    setErrorMsg(null);
    await onConfirm(cleaned);
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      placement="right"
      title={`${COPY.review.splitDrawerTitle}: ${theme.title}`}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            {COPY.review.cancelAction}
          </Button>
          <Button variant="primary" onClick={() => void handleSubmit()} disabled={submitting}>
            {submitting ? "Splitting" : COPY.review.splitSubmitButton}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <p className="text-xs text-muted">
          Drag quotes between groups or use the group selector on any quote card. Every group must
          have a title and at least one quote.
        </p>

        <div className="space-y-4">
          {groups.map((group, groupIdx) => (
            <section
              key={group.localId}
              aria-label={`Split group ${groupIdx + 1}`}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                if (draggedClaimId) {
                  moveClaimToGroup(draggedClaimId, group.localId);
                  setDraggedClaimId(null);
                }
              }}
              className="space-y-3 rounded-card border border-rule bg-paper p-3.5"
            >
              <div className="flex items-center gap-2">
                <label htmlFor={`split-title-${group.localId}`} className="sr-only">
                  Group {groupIdx + 1} title
                </label>
                <input
                  id={`split-title-${group.localId}`}
                  type="text"
                  value={group.title}
                  maxLength={MAX_THEME_TITLE_CHARS}
                  onChange={(e) => {
                    const nextTitle = e.target.value;
                    setGroups((prev) =>
                      prev.map((row) =>
                        row.localId === group.localId ? { ...row, title: nextTitle } : row,
                      ),
                    );
                  }}
                  className="min-h-[40px] flex-1 rounded-button border border-rule bg-surface px-3 py-1.5 text-sm font-medium text-ink focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent"
                />
                {groups.length > 2 ? (
                  <Button
                    variant="danger-outline"
                    aria-label={`Remove group ${groupIdx + 1}`}
                    onClick={() => handleRemoveGroup(group.localId)}
                    className="px-3"
                  >
                    <Trash2 className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
                  </Button>
                ) : null}
              </div>

              {group.claimIds.length === 0 ? (
                <p className="rounded-button border border-dashed border-rule bg-surface px-3 py-4 text-center text-xs text-muted">
                  Drop a quote here or move one using its selector
                </p>
              ) : (
                <ul className="space-y-2">
                  {group.claimIds.map((claimId) => {
                    const claim = claimsById.get(claimId);
                    if (!claim) return null;
                    return (
                      <li
                        key={claimId}
                        draggable
                        onDragStart={() => setDraggedClaimId(claimId)}
                        className="flex flex-col gap-2 rounded-button border border-rule bg-surface p-2.5 text-xs"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex items-center gap-1.5">
                            <GripVertical
                              className="h-4 w-4 shrink-0 text-muted"
                              strokeWidth={1.5}
                              aria-hidden="true"
                            />
                            <span className="font-mono font-medium text-ink">
                              {claim.participant_id}
                            </span>
                          </div>
                          <label htmlFor={`move-${claimId}`} className="sr-only">
                            Assign quote from {claim.participant_id} to group
                          </label>
                          <select
                            id={`move-${claimId}`}
                            value={group.localId}
                            onChange={(e) => moveClaimToGroup(claimId, e.target.value)}
                            className="min-h-[40px] rounded-button border border-rule bg-paper px-2 py-1 text-xs text-ink focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent"
                          >
                            {groups.map((optionGroup, optIdx) => (
                              <option key={optionGroup.localId} value={optionGroup.localId}>
                                Group {optIdx + 1}
                              </option>
                            ))}
                          </select>
                        </div>
                        <p className="font-serif italic text-ink">&ldquo;{claim.quote}&rdquo;</p>
                      </li>
                    );
                  })}
                </ul>
              )}
            </section>
          ))}
        </div>

        {groups.length < theme.claims.length ? (
          <Button variant="secondary" onClick={handleAddGroup}>
            <Plus className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
            <span>{COPY.review.splitAddGroupButton}</span>
          </Button>
        ) : null}

        {errorMsg ? (
          <p className="text-xs font-medium text-rejected" role="alert">
            {errorMsg}
          </p>
        ) : null}
      </div>
    </Modal>
  );
}
