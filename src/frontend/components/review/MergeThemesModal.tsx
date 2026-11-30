"use client";

import { useEffect, useId, useState } from "react";
import { Button, Modal } from "@/components/ui";
import { COPY } from "@/lib/copy";
import type { ReviewTheme } from "@/lib/types";
import { MAX_THEME_TITLE_CHARS, MIN_THEME_TITLE_CHARS } from "@/lib/validation";

export interface MergeThemesModalProps {
  open: boolean;
  themes: ReviewTheme[];
  initialSelectedIds: string[];
  submitting: boolean;
  onClose: () => void;
  onConfirm: (themeIds: string[], newTitle: string) => Promise<void> | void;
}

export function MergeThemesModal({
  open,
  themes,
  initialSelectedIds,
  submitting,
  onClose,
  onConfirm,
}: MergeThemesModalProps) {
  const titleInputId = useId();
  const [selectedIds, setSelectedIds] = useState<string[]>(initialSelectedIds);
  const [newTitle, setNewTitle] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setSelectedIds(initialSelectedIds);
    const first = themes.find((t) => initialSelectedIds.includes(t.id));
    setNewTitle(first ? first.title.slice(0, MAX_THEME_TITLE_CHARS) : "");
    setErrorMsg(null);
  }, [open, initialSelectedIds, themes]);

  const toggleId = (themeId: string) => {
    setSelectedIds((prev) =>
      prev.includes(themeId) ? prev.filter((id) => id !== themeId) : [...prev, themeId],
    );
  };

  const handleSubmit = async () => {
    const cleanTitle = newTitle.trim().replace(/\s+/g, " ");
    if (selectedIds.length < 2) {
      setErrorMsg("Select at least 2 active themes to merge.");
      return;
    }
    if (cleanTitle.length < MIN_THEME_TITLE_CHARS || cleanTitle.length > MAX_THEME_TITLE_CHARS) {
      setErrorMsg(`Title must be ${MIN_THEME_TITLE_CHARS}-${MAX_THEME_TITLE_CHARS} characters.`);
      return;
    }
    setErrorMsg(null);
    await onConfirm(selectedIds, cleanTitle);
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={COPY.review.mergeModalTitle}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            {COPY.review.cancelAction}
          </Button>
          <Button
            variant="primary"
            onClick={() => void handleSubmit()}
            disabled={submitting || selectedIds.length < 2}
          >
            {submitting ? "Merging" : COPY.review.mergeSubmitButton}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <p className="text-xs text-muted">
          Choose at least 2 active themes to combine into a new proposed theme. Source themes are
          marked merged cleanly in the audit log.
        </p>

        <fieldset className="space-y-2">
          <legend className="text-sm font-medium text-ink">Themes to merge</legend>
          <div className="max-h-52 space-y-2 overflow-y-auto pr-1">
            {themes.map((theme) => {
              const checked = selectedIds.includes(theme.id);
              return (
                <label
                  key={theme.id}
                  className={[
                    "flex cursor-pointer items-center justify-between gap-3 rounded-button border p-2.5 text-sm",
                    checked ? "border-accent bg-accent-tint" : "border-rule bg-paper",
                  ].join(" ")}
                >
                  <span className="flex min-w-0 items-center gap-2.5">
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleId(theme.id)}
                      className="h-4 w-4 shrink-0 accent-accent"
                    />
                    <span className="truncate font-medium text-ink">{theme.title}</span>
                  </span>
                  <span className="shrink-0 font-mono text-xs tabular-nums text-muted">
                    {theme.unique_participants}/{theme.total_interviewees}
                  </span>
                </label>
              );
            })}
          </div>
        </fieldset>

        <div className="space-y-1.5">
          <label htmlFor={titleInputId} className="block text-sm font-medium text-ink">
            {COPY.review.mergeNewTitleLabel}
          </label>
          <input
            id={titleInputId}
            type="text"
            value={newTitle}
            maxLength={MAX_THEME_TITLE_CHARS}
            onChange={(e) => setNewTitle(e.target.value)}
            placeholder="Enter combined theme title"
            className="min-h-[40px] w-full rounded-button border border-rule bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent"
          />
        </div>

        {errorMsg ? (
          <p className="text-xs font-medium text-rejected" role="alert">
            {errorMsg}
          </p>
        ) : null}
      </div>
    </Modal>
  );
}
