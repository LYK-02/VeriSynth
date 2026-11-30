"use client";

import { useEffect, useRef, useState } from "react";
import { Check, Eye, GitMerge, Pencil, Split, X } from "lucide-react";
import { Badge, Button, CountBar } from "@/components/ui";
import { COPY } from "@/lib/copy";
import type { ReviewTheme } from "@/lib/types";
import {
  MAX_DECISION_NOTE_CHARS,
  MAX_THEME_TITLE_CHARS,
  MIN_THEME_TITLE_CHARS,
} from "@/lib/validation";

export interface ThemeRowProps {
  theme: ReviewTheme;
  selected: boolean;
  readOnly: boolean;
  busy: boolean;
  rejectOpen: boolean;
  mergeMode: boolean;
  mergeSelected: boolean;
  onSelect: () => void;
  onOpenEvidenceMobile?: () => void;
  onApprove: () => void;
  onOpenReject: () => void;
  onCancelReject: () => void;
  onConfirmReject: (note?: string) => void;
  onRename: (newTitle: string) => Promise<void> | void;
  onOpenSplit: () => void;
  onToggleMergeSelect: () => void;
}

export function ThemeRow({
  theme,
  selected,
  readOnly,
  busy,
  rejectOpen,
  mergeMode,
  mergeSelected,
  onSelect,
  onOpenEvidenceMobile,
  onApprove,
  onOpenReject,
  onCancelReject,
  onConfirmReject,
  onRename,
  onOpenSplit,
  onToggleMergeSelect,
}: ThemeRowProps) {
  const [renaming, setRenaming] = useState(false);
  const [titleDraft, setTitleDraft] = useState(theme.title);
  const [renameError, setRenameError] = useState<string | null>(null);
  const [rejectNote, setRejectNote] = useState("");
  const rejectInputRef = useRef<HTMLInputElement>(null);
  const renameInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    setTitleDraft(theme.title);
  }, [theme.title]);

  useEffect(() => {
    if (rejectOpen) {
      setRejectNote("");
      rejectInputRef.current?.focus();
    }
  }, [rejectOpen]);

  useEffect(() => {
    if (renaming) {
      renameInputRef.current?.focus();
    }
  }, [renaming]);

  const claimTypes = Array.from(new Set(theme.claims.map((c) => c.type)));
  const isApproved = theme.status === "approved";

  const handleSaveRename = async () => {
    const clean = titleDraft.trim().replace(/\s+/g, " ");
    if (clean.length < MIN_THEME_TITLE_CHARS || clean.length > MAX_THEME_TITLE_CHARS) {
      setRenameError(`Title must be ${MIN_THEME_TITLE_CHARS}-${MAX_THEME_TITLE_CHARS} characters.`);
      return;
    }
    setRenameError(null);
    setRenaming(false);
    if (clean !== theme.title) {
      await onRename(clean);
    }
  };

  return (
    <article
      aria-current={selected ? "true" : undefined}
      className={[
        "rounded-card border bg-surface p-4 shadow-subtle transition-[border-color,background-color] duration-fast",
        selected ? "border-accent ring-1 ring-accent" : "border-rule",
      ].join(" ")}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1 space-y-2.5">
          {mergeMode ? (
            <label className="flex cursor-pointer items-center gap-2 text-xs font-medium text-accent">
              <input
                type="checkbox"
                checked={mergeSelected}
                disabled={busy || readOnly}
                onChange={onToggleMergeSelect}
                className="h-4 w-4 shrink-0 accent-accent"
              />
              <span>Select for merge</span>
            </label>
          ) : null}

          {renaming ? (
            <div className="space-y-2">
              <label htmlFor={`rename-${theme.id}`} className="sr-only">
                Rename theme {theme.title}
              </label>
              <div className="flex flex-wrap items-center gap-2">
                <input
                  id={`rename-${theme.id}`}
                  ref={renameInputRef}
                  type="text"
                  value={titleDraft}
                  maxLength={MAX_THEME_TITLE_CHARS}
                  onChange={(e) => setTitleDraft(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      void handleSaveRename();
                    } else if (e.key === "Escape") {
                      e.preventDefault();
                      setRenaming(false);
                      setTitleDraft(theme.title);
                      setRenameError(null);
                    }
                  }}
                  className="min-h-[40px] flex-1 rounded-button border border-rule bg-surface px-3 py-1.5 text-sm font-medium text-ink focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent"
                />
                <Button variant="primary" onClick={() => void handleSaveRename()} disabled={busy}>
                  {COPY.review.saveAction}
                </Button>
                <Button
                  variant="secondary"
                  onClick={() => {
                    setRenaming(false);
                    setTitleDraft(theme.title);
                    setRenameError(null);
                  }}
                >
                  {COPY.review.cancelAction}
                </Button>
              </div>
              {renameError ? (
                <p className="text-xs font-medium text-rejected" role="alert">
                  {renameError}
                </p>
              ) : null}
            </div>
          ) : (
            <button
              type="button"
              onClick={onSelect}
              aria-pressed={selected}
              className="block w-full rounded-button text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
            >
              <span className="font-serif text-base font-bold leading-snug text-ink">
                {theme.title}
              </span>
            </button>
          )}

          <div className="flex flex-wrap items-center gap-2">
            <Badge
              variant={isApproved ? "verified" : "proposed"}
              label={isApproved ? "Approved" : "Proposed"}
            />
            {theme.weak ? <Badge variant="weak" label="Weak signal" /> : null}
            {claimTypes.map((typeLabel) => (
              <span
                key={typeLabel}
                className="rounded-button border border-rule bg-paper px-2 py-0.5 font-mono text-xs text-muted"
              >
                {typeLabel}
              </span>
            ))}
          </div>

          <CountBar
            unique={theme.unique_participants}
            total={theme.total_interviewees}
            weak={theme.weak}
          />
        </div>

        {onOpenEvidenceMobile ? (
          <Button
            variant="secondary"
            onClick={onOpenEvidenceMobile}
            aria-label={`Inspect evidence for ${theme.title}`}
            className="shrink-0 px-3 lg:hidden"
          >
            <Eye className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
            <span className="sr-only sm:not-sr-only">Evidence</span>
          </Button>
        ) : null}
      </div>

      {!readOnly ? (
        <div
          role="group"
          aria-label={`Actions for ${theme.title}`}
          className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-rule pt-3"
        >
          <Button
            variant="approve-outline"
            disabled={busy || isApproved}
            onClick={onApprove}
            aria-label={`Approve ${theme.title}`}
            className="gap-1.5 px-2.5 text-xs"
          >
            <Check className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
            <span>{COPY.review.approveAction}</span>
          </Button>

          <Button
            variant="danger-outline"
            disabled={busy}
            onClick={onOpenReject}
            aria-label={`Reject ${theme.title}`}
            className="gap-1.5 px-2.5 text-xs"
          >
            <X className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
            <span>{COPY.review.rejectAction}</span>
          </Button>

          <Button
            variant="secondary"
            disabled={busy}
            onClick={() => setRenaming(true)}
            aria-label={`Rename ${theme.title}`}
            className="gap-1.5 px-2.5 text-xs"
          >
            <Pencil className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
            <span>{COPY.review.renameAction}</span>
          </Button>

          <Button
            variant="secondary"
            disabled={busy || theme.claims.length < 2}
            onClick={onOpenSplit}
            aria-label={`Split ${theme.title}`}
            title={
              theme.claims.length < 2 ? "Requires at least 2 verified claims to split" : undefined
            }
            className="gap-1.5 px-2.5 text-xs"
          >
            <Split className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
            <span>{COPY.review.splitAction}</span>
          </Button>

          {!mergeMode ? (
            <Button
              variant="secondary"
              disabled={busy}
              onClick={onToggleMergeSelect}
              aria-label={`Merge ${theme.title} with another theme`}
              className="gap-1.5 px-2.5 text-xs"
            >
              <GitMerge className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
              <span>{COPY.review.mergeAction}</span>
            </Button>
          ) : null}
        </div>
      ) : null}

      {rejectOpen && !readOnly ? (
        <div className="mt-3 flex flex-col gap-2 rounded-button border border-rejected/40 bg-rejected-tint p-3 sm:flex-row sm:items-center">
          <label htmlFor={`reject-note-${theme.id}`} className="sr-only">
            Reject reason for {theme.title}
          </label>
          <input
            id={`reject-note-${theme.id}`}
            ref={rejectInputRef}
            type="text"
            value={rejectNote}
            maxLength={MAX_DECISION_NOTE_CHARS}
            placeholder={COPY.review.rejectNotePlaceholder}
            onChange={(e) => setRejectNote(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                onConfirmReject(rejectNote.trim() || undefined);
              } else if (e.key === "Escape") {
                e.preventDefault();
                onCancelReject();
              }
            }}
            className="min-h-[40px] flex-1 rounded-button border border-rule bg-surface px-3 py-1.5 text-sm text-ink placeholder:text-muted focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent"
          />
          <div className="flex items-center gap-2">
            <Button
              variant="danger-outline"
              disabled={busy}
              onClick={() => onConfirmReject(rejectNote.trim() || undefined)}
              className="px-3 text-xs"
            >
              {COPY.review.rejectConfirm}
            </Button>
            <Button variant="secondary" onClick={onCancelReject} className="px-3 text-xs">
              {COPY.review.cancelAction}
            </Button>
          </div>
        </div>
      ) : null}
    </article>
  );
}
