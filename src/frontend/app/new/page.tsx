"use client";

import { useCallback, useId, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import useSWR from "swr";
import { FileText, Plus, Trash2, Upload, X } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ResponsibleAiModal } from "@/components/ResponsibleAiModal";
import { Badge, Banner, Button, Card } from "@/components/ui";
import {
  ApiClientError,
  createRun,
  getHealth,
  startRun,
  uploadInterviewFile,
  uploadInterviewPaste,
} from "@/lib/api";
import { COPY } from "@/lib/copy";
import type { LocalDraftInterview } from "@/lib/types";
import { useColdStartNotice } from "@/lib/useColdStartNotice";
import {
  ALLOWED_AUDIO_EXTENSIONS,
  ALLOWED_EXTENSIONS,
  collectMissingStartRequirements,
  countWords,
  getExtension,
  isLikelyAudioBytes,
  isLikelyBinaryBytes,
  MAX_AUDIO_BYTES,
  MAX_HYPOTHESES,
  MAX_HYPOTHESIS_CHARS,
  MAX_INTERVIEWS,
  MAX_TEXT_BYTES,
  MAX_TEXT_WORDS,
  MIN_HYPOTHESES,
  MIN_READY_WORDS,
  nextDefaultParticipantLabel,
  validateHypothesisText,
  validateParticipantLabel,
  validateScrubName,
} from "@/lib/validation";

async function parseFileToDraft(
  file: File,
  existing: LocalDraftInterview[],
  audioEnabled: boolean,
): Promise<LocalDraftInterview> {
  const localId = crypto.randomUUID();
  const label = nextDefaultParticipantLabel(existing);
  const ext = getExtension(file.name);
  const isAudioExt = ALLOWED_AUDIO_EXTENSIONS.includes(
    ext as (typeof ALLOWED_AUDIO_EXTENSIONS)[number],
  );

  if (isAudioExt) {
    if (!audioEnabled) {
      return {
        localId,
        participantLabel: label,
        sourceType: "file",
        originalName: file.name,
        wordCount: 0,
        status: "error",
        errorMessage: `Audio upload is not enabled on this server. Allowed: .txt, .vtt, .md.`,
        warnings: [],
      };
    }
    if (file.size <= 0) {
      return {
        localId,
        participantLabel: label,
        sourceType: "file",
        originalName: file.name,
        wordCount: 0,
        status: "error",
        errorMessage: "Audio file is empty.",
        warnings: [],
      };
    }
    if (file.size > MAX_AUDIO_BYTES) {
      return {
        localId,
        participantLabel: label,
        sourceType: "file",
        originalName: file.name,
        wordCount: 0,
        status: "error",
        errorMessage: "Audio file exceeds the 25 MB free-tier upload limit.",
        warnings: [],
      };
    }
    const headerBytes = new Uint8Array(await file.slice(0, 64).arrayBuffer());
    if (!isLikelyAudioBytes(headerBytes, ext)) {
      return {
        localId,
        participantLabel: label,
        sourceType: "file",
        originalName: file.name,
        wordCount: 0,
        status: "error",
        errorMessage: `Invalid ${ext} audio header; upload valid .mp3, .wav, or .m4a audio.`,
        warnings: [],
      };
    }
    return {
      localId,
      participantLabel: label,
      sourceType: "file",
      originalName: file.name,
      wordCount: 0,
      status: "pending",
      warnings: [COPY.newRun.audioSubtleWarning],
      file,
    };
  }

  if (!ALLOWED_EXTENSIONS.includes(ext as (typeof ALLOWED_EXTENSIONS)[number])) {
    return {
      localId,
      participantLabel: label,
      sourceType: "file",
      originalName: file.name,
      wordCount: 0,
      status: "error",
      errorMessage: `Unsupported extension "${ext || "(none)"}". Allowed: .txt, .vtt, .md.`,
      warnings: [],
    };
  }
  if (file.size > MAX_TEXT_BYTES) {
    return {
      localId,
      participantLabel: label,
      sourceType: "file",
      originalName: file.name,
      wordCount: 0,
      status: "error",
      errorMessage: "File exceeds 1 MB text size limit.",
      warnings: [],
    };
  }

  const buffer = await file.arrayBuffer();
  const bytes = new Uint8Array(buffer);
  if (isLikelyBinaryBytes(bytes)) {
    return {
      localId,
      participantLabel: label,
      sourceType: "file",
      originalName: file.name,
      wordCount: 0,
      status: "error",
      errorMessage: "Binary content detected; upload plain UTF-8 text only.",
      warnings: [],
    };
  }

  let text = "";
  const warnings: string[] = [];
  try {
    text = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    text = new TextDecoder("iso-8859-1").decode(bytes);
    warnings.push("Decoded using latin-1 fallback.");
  }

  const words = countWords(text);
  if (words === 0) {
    return {
      localId,
      participantLabel: label,
      sourceType: "file",
      originalName: file.name,
      wordCount: 0,
      status: "error",
      errorMessage: "File is empty.",
      warnings: [],
    };
  }
  if (words > MAX_TEXT_WORDS) {
    return {
      localId,
      participantLabel: label,
      sourceType: "file",
      originalName: file.name,
      wordCount: words,
      status: "error",
      errorMessage: `Exceeds ${MAX_TEXT_WORDS.toLocaleString()} word limit (${words} words).`,
      warnings: [],
    };
  }

  const normalized = text.trim().replace(/\s+/g, " ").toLowerCase();
  if (existing.some((item) => item.contentHash === normalized)) {
    warnings.push(COPY.newRun.duplicateWarning);
  }

  return {
    localId,
    participantLabel: label,
    sourceType: "file",
    originalName: file.name,
    wordCount: words,
    status: words >= MIN_READY_WORDS ? "ready" : "too_short",
    warnings,
    file,
    contentHash: normalized,
  };
}

export default function NewRunPage() {
  const router = useRouter();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const tooltipId = useId();
  const nameInputId = useId();

  const [hypotheses, setHypotheses] = useState<string[]>([""]);
  const [touchedHypotheses, setTouchedHypotheses] = useState<boolean[]>([false]);
  const [interviews, setInterviews] = useState<LocalDraftInterview[]>([]);
  const [inputTab, setInputTab] = useState<"upload" | "paste">("upload");
  const [dragActive, setDragActive] = useState(false);

  const [pasteLabel, setPasteLabel] = useState("");
  const [pasteText, setPasteText] = useState("");
  const [pasteError, setPasteError] = useState<string | null>(null);

  const [namesToScrub, setNamesToScrub] = useState<string[]>([]);
  const [nameDraft, setNameDraft] = useState("");
  const [nameError, setNameError] = useState<string | null>(null);

  const [consent, setConsent] = useState(false);
  const [consentTouched, setConsentTouched] = useState(false);
  const [aiModalOpen, setAiModalOpen] = useState(false);

  const [showTooltip, setShowTooltip] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const coldStartVisible = useColdStartNotice(submitting);

  const { data: health } = useSWR("/health", getHealth, {
    revalidateOnFocus: false,
    shouldRetryOnError: false,
  });
  const audioEnabled = Boolean(health?.providers?.groq);

  const readyCount = useMemo(
    () => interviews.filter((item) => item.status === "ready" || item.status === "pending").length,
    [interviews],
  );
  const validNonErrorCount = useMemo(
    () => interviews.filter((item) => item.status !== "error").length,
    [interviews],
  );
  const missingRequirements = useMemo(
    () => collectMissingStartRequirements({ hypotheses, interviews, consent }),
    [hypotheses, interviews, consent],
  );
  const canStart = missingRequirements.length === 0 && !submitting;

  const handleFilesSelected = useCallback(
    async (files: FileList | null) => {
      if (!files || files.length === 0) return;
      setSubmitError(null);
      const additions: LocalDraftInterview[] = [];
      for (const file of Array.from(files)) {
        const draft = await parseFileToDraft(file, [...interviews, ...additions], audioEnabled);
        additions.push(draft);
      }
      setInterviews((prev) => [...prev, ...additions]);
    },
    [audioEnabled, interviews],
  );

  const handleAddPaste = () => {
    setPasteError(null);
    const words = countWords(pasteText);
    if (words === 0) {
      setPasteError("Pasted interview text cannot be empty.");
      return;
    }
    if (words > MAX_TEXT_WORDS) {
      setPasteError(`Exceeds ${MAX_TEXT_WORDS.toLocaleString()} word limit.`);
      return;
    }
    if (new Blob([pasteText]).size > MAX_TEXT_BYTES) {
      setPasteError("Pasted text exceeds 1 MB limit.");
      return;
    }

    const label = pasteLabel.trim() || nextDefaultParticipantLabel(interviews);
    const allLabels = [...interviews.map((i) => i.participantLabel), label];
    const labelErr = validateParticipantLabel(label, allLabels, allLabels.length - 1);
    if (labelErr) {
      setPasteError(labelErr);
      return;
    }

    const normalized = pasteText.trim().replace(/\s+/g, " ").toLowerCase();
    const warnings: string[] = [];
    if (interviews.some((item) => item.contentHash === normalized)) {
      warnings.push(COPY.newRun.duplicateWarning);
    }

    const next: LocalDraftInterview = {
      localId: crypto.randomUUID(),
      participantLabel: label,
      sourceType: "paste",
      originalName: `${label}_notes.txt`,
      wordCount: words,
      status: words >= MIN_READY_WORDS ? "ready" : "too_short",
      warnings,
      pastedText: pasteText,
      contentHash: normalized,
    };
    setInterviews((prev) => [...prev, next]);
    setPasteLabel("");
    setPasteText("");
  };

  const handleAddName = () => {
    const err = validateScrubName(nameDraft, namesToScrub);
    if (err) {
      setNameError(err);
      return;
    }
    const clean = nameDraft.trim().replace(/\s+/g, " ");
    setNamesToScrub((prev) => [...prev, clean]);
    setNameDraft("");
    setNameError(null);
  };

  const handleStartAnalysis = async () => {
    setTouchedHypotheses(hypotheses.map(() => true));
    setConsentTouched(true);
    if (!canStart) return;

    setSubmitting(true);
    setSubmitError(null);
    try {
      const created = await createRun({
        hypotheses: hypotheses.map((h) => h.trim().replace(/\s+/g, " ")),
        consent: true,
        names_to_scrub: namesToScrub,
      });

      for (const item of interviews) {
        if (item.status === "error") continue;
        setInterviews((prev) =>
          prev.map((row) => (row.localId === item.localId ? { ...row, status: "uploading" } : row)),
        );
        try {
          if (item.sourceType === "file" && item.file) {
            await uploadInterviewFile(
              created.run_id,
              created.token,
              item.file,
              item.participantLabel,
            );
          } else if (item.pastedText !== undefined) {
            await uploadInterviewPaste(
              created.run_id,
              created.token,
              item.pastedText,
              item.participantLabel,
              item.originalName,
            );
          }
          setInterviews((prev) =>
            prev.map((row) =>
              row.localId === item.localId
                ? {
                    ...row,
                    status:
                      item.status === "pending"
                        ? "pending"
                        : item.wordCount >= MIN_READY_WORDS
                          ? "ready"
                          : "too_short",
                  }
                : row,
            ),
          );
        } catch (uploadErr) {
          const msg = uploadErr instanceof ApiClientError ? uploadErr.message : "Upload failed.";
          setInterviews((prev) =>
            prev.map((row) =>
              row.localId === item.localId ? { ...row, status: "error", errorMessage: msg } : row,
            ),
          );
          throw uploadErr;
        }
      }

      await startRun(created.run_id, created.token);
      router.push(`/runs/${created.run_id}/processing`);
    } catch (err) {
      const msg =
        err instanceof ApiClientError
          ? err.message
          : "Could not start the analysis run. Please check your inputs and retry.";
      setSubmitError(msg);
      setSubmitting(false);
    }
  };

  const nonErrorLabels = interviews.map((i) => i.participantLabel);

  return (
    <AppShell>
      <div className="mx-auto max-w-3xl space-y-6">
        <header className="space-y-2">
          <h1 className="font-serif text-3xl text-ink sm:text-4xl">{COPY.newRun.heading}</h1>
          <p className="text-base text-muted">{COPY.newRun.subheading}</p>
        </header>

        {submitError ? (
          <Banner variant="error" title="Could not start analysis">
            {submitError}
          </Banner>
        ) : null}

        {/* Card 1: Hypotheses */}
        <Card className="space-y-4">
          <div className="space-y-1">
            <h2 className="font-serif text-xl text-ink">{COPY.newRun.card1Title}</h2>
            <p className="text-sm text-muted">{COPY.newRun.card1Helper}</p>
          </div>

          <div className="space-y-4">
            {hypotheses.map((value, idx) => {
              const trimmedLen = value.trim().replace(/\s+/g, " ").length;
              const error = validateHypothesisText(value, hypotheses, idx);
              const showError = touchedHypotheses[idx] && error !== null;
              const inputId = `hypothesis-input-${idx}`;
              const errId = `hypothesis-error-${idx}`;

              return (
                <div key={idx} className="space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <label htmlFor={inputId} className="text-sm font-medium text-ink">
                      Hypothesis {idx + 1}
                    </label>
                    <span className="font-mono text-xs tabular-nums text-muted">
                      {trimmedLen}/{MAX_HYPOTHESIS_CHARS}
                    </span>
                  </div>
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-start">
                    <textarea
                      id={inputId}
                      rows={2}
                      value={value}
                      maxLength={MAX_HYPOTHESIS_CHARS + 20}
                      placeholder={COPY.newRun.hypothesisPlaceholder}
                      aria-invalid={showError}
                      aria-describedby={showError ? errId : undefined}
                      onBlur={() =>
                        setTouchedHypotheses((prev) =>
                          prev.map((flag, i) => (i === idx ? true : flag)),
                        )
                      }
                      onChange={(e) => {
                        const nextVal = e.target.value.replace(/[\r\n]+/g, " ");
                        setHypotheses((prev) => prev.map((h, i) => (i === idx ? nextVal : h)));
                      }}
                      className="min-h-[48px] w-full resize-none rounded-button border border-rule bg-surface px-3 py-2 text-sm leading-relaxed text-ink placeholder:text-muted focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent focus:ring-offset-1"
                    />
                    {hypotheses.length > MIN_HYPOTHESES ? (
                      <Button
                        variant="secondary"
                        aria-label={`Remove hypothesis ${idx + 1}`}
                        onClick={() => {
                          setHypotheses((prev) => prev.filter((_, i) => i !== idx));
                          setTouchedHypotheses((prev) => prev.filter((_, i) => i !== idx));
                        }}
                        className="shrink-0 self-start"
                      >
                        <Trash2 className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
                        <span>{COPY.newRun.removeHypothesis}</span>
                      </Button>
                    ) : null}
                  </div>
                  {showError ? (
                    <p id={errId} className="text-xs font-medium text-rejected" role="alert">
                      {error}
                    </p>
                  ) : null}
                </div>
              );
            })}
          </div>

          {hypotheses.length < MAX_HYPOTHESES ? (
            <Button
              variant="secondary"
              onClick={() => {
                setHypotheses((prev) => [...prev, ""]);
                setTouchedHypotheses((prev) => [...prev, false]);
              }}
            >
              <Plus className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
              <span>{COPY.newRun.addHypothesis}</span>
            </Button>
          ) : null}
        </Card>

        {/* Card 2: Interviews */}
        <Card className="space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div className="space-y-1">
              <h2 className="font-serif text-xl text-ink">{COPY.newRun.card2Title}</h2>
              <p className="text-sm text-muted">
                {audioEnabled ? COPY.newRun.card2HelperWithAudio : COPY.newRun.card2Helper}
              </p>
            </div>
            <span
              className="rounded-button border border-rule bg-paper px-3 py-1 font-mono text-xs font-medium tabular-nums text-ink"
              aria-live="polite"
            >
              {readyCount} {COPY.newRun.minProgressSuffix}
            </span>
          </div>

          <div
            className="flex gap-2 border-b border-rule pb-3"
            role="tablist"
            aria-label="Interview input mode"
          >
            <Button
              role="tab"
              aria-selected={inputTab === "upload"}
              variant={inputTab === "upload" ? "primary" : "secondary"}
              onClick={() => setInputTab("upload")}
            >
              <Upload className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
              <span>{COPY.newRun.tabDrop}</span>
            </Button>
            <Button
              role="tab"
              aria-selected={inputTab === "paste"}
              variant={inputTab === "paste" ? "primary" : "secondary"}
              onClick={() => setInputTab("paste")}
            >
              <FileText className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
              <span>{COPY.newRun.tabPaste}</span>
            </Button>
          </div>

          {inputTab === "upload" ? (
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                void handleFilesSelected(e.dataTransfer.files);
              }}
              className={[
                "flex flex-col items-center justify-center gap-3 rounded-card border-2 border-dashed p-6 text-center transition-colors duration-fast",
                dragActive ? "border-accent bg-accent-tint" : "border-rule bg-paper",
              ].join(" ")}
            >
              <Upload className="h-5 w-5 text-accent" strokeWidth={1.5} aria-hidden="true" />
              <div className="space-y-1">
                <p className="text-sm font-medium text-ink">
                  {audioEnabled ? COPY.newRun.dropTitleWithAudio : COPY.newRun.dropTitle}
                </p>
                <p className="text-xs text-muted">{COPY.newRun.dropSubtitle}</p>
              </div>
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept={audioEnabled ? ".txt,.vtt,.md,.mp3,.wav,.m4a" : ".txt,.vtt,.md"}
                aria-label="Upload interview files"
                onChange={(e) => {
                  void handleFilesSelected(e.target.files);
                  e.target.value = "";
                }}
                className="sr-only"
              />
              <Button variant="secondary" onClick={() => fileInputRef.current?.click()}>
                {COPY.newRun.browseFiles}
              </Button>
            </div>
          ) : (
            <div className="space-y-3 rounded-card border border-rule bg-paper p-4">
              <div className="space-y-1">
                <label htmlFor="paste-label-input" className="text-sm font-medium text-ink">
                  Participant label
                </label>
                <input
                  id="paste-label-input"
                  type="text"
                  value={pasteLabel}
                  maxLength={20}
                  placeholder={COPY.newRun.pasteLabelPlaceholder}
                  onChange={(e) => setPasteLabel(e.target.value)}
                  className="min-h-[40px] w-full rounded-button border border-rule bg-surface px-3 py-2 font-mono text-sm text-ink placeholder:text-muted focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent"
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="paste-text-area" className="text-sm font-medium text-ink">
                  Interview notes
                </label>
                <textarea
                  id="paste-text-area"
                  rows={5}
                  value={pasteText}
                  placeholder={COPY.newRun.pasteTextPlaceholder}
                  onChange={(e) => setPasteText(e.target.value)}
                  className="w-full rounded-button border border-rule bg-surface p-3 text-sm text-ink placeholder:text-muted focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent"
                />
                <p className="font-mono text-xs text-muted">{countWords(pasteText)} words</p>
              </div>
              {pasteError ? (
                <p className="text-xs font-medium text-rejected" role="alert">
                  {pasteError}
                </p>
              ) : null}
              <Button variant="secondary" onClick={handleAddPaste}>
                {COPY.newRun.pasteAddButton}
              </Button>
            </div>
          )}

          {validNonErrorCount > MAX_INTERVIEWS ? (
            <Banner variant="error" title="Too many interviews">
              Maximum {MAX_INTERVIEWS} interviews allowed per run; remove{" "}
              {validNonErrorCount - MAX_INTERVIEWS}.
            </Banner>
          ) : null}

          {interviews.length === 0 ? (
            <p className="rounded-card border border-rule bg-paper px-4 py-3 text-sm text-muted">
              {COPY.newRun.emptyInterviews}
            </p>
          ) : (
            <ul className="space-y-2.5" aria-label="Added interviews">
              {interviews.map((item, idx) => {
                const labelError =
                  item.status !== "error"
                    ? validateParticipantLabel(item.participantLabel, nonErrorLabels, idx)
                    : null;

                return (
                  <li
                    key={item.localId}
                    className={[
                      "flex items-start justify-between gap-3 rounded-card border p-3 sm:items-center",
                      item.status === "error"
                        ? "border-rejected/40 bg-rejected-tint"
                        : "border-rule bg-paper",
                    ].join(" ")}
                  >
                    <div className="min-w-0 flex-1 space-y-1.5">
                      <div className="flex flex-wrap items-center gap-2">
                        {item.status !== "error" ? (
                          <input
                            type="text"
                            aria-label={`Participant label for ${item.originalName}`}
                            value={item.participantLabel}
                            maxLength={20}
                            onChange={(e) => {
                              const nextLabel = e.target.value;
                              setInterviews((prev) =>
                                prev.map((row) =>
                                  row.localId === item.localId
                                    ? { ...row, participantLabel: nextLabel }
                                    : row,
                                ),
                              );
                            }}
                            className="min-h-[40px] w-20 rounded-button border border-rule bg-surface px-2.5 py-1 font-mono text-xs font-medium text-ink focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent"
                          />
                        ) : null}
                        <span className="truncate text-sm font-medium text-ink">
                          {item.originalName}
                        </span>
                        <span className="font-mono text-xs tabular-nums text-muted">
                          {item.status === "pending" ? "Audio" : `${item.wordCount} words`}
                        </span>
                        {item.status === "ready" ? (
                          <Badge variant="verified" label="Ready" />
                        ) : item.status === "pending" ? (
                          <Badge variant="proposed" label={COPY.newRun.audioPendingTag} />
                        ) : item.status === "too_short" ? (
                          <Badge variant="weak" label={COPY.newRun.tooShortTag} />
                        ) : item.status === "uploading" ? (
                          <Badge variant="proposed" label="Uploading" />
                        ) : (
                          <Badge variant="rejected" label="Invalid file" />
                        )}
                      </div>
                      {item.errorMessage ? (
                        <p className="text-xs font-medium text-rejected" role="alert">
                          {item.errorMessage}
                        </p>
                      ) : null}
                      {labelError ? (
                        <p className="text-xs font-medium text-rejected" role="alert">
                          {labelError}
                        </p>
                      ) : null}
                      {item.warnings.map((w, wIdx) => (
                        <p key={wIdx} className="text-xs text-muted">
                          {w}
                        </p>
                      ))}
                    </div>

                    <Button
                      variant="danger-outline"
                      aria-label={`Remove ${item.originalName}`}
                      onClick={() =>
                        setInterviews((prev) => prev.filter((row) => row.localId !== item.localId))
                      }
                      className="shrink-0 px-3"
                    >
                      <Trash2 className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
                      <span className="sr-only sm:not-sr-only">{COPY.newRun.removeInterview}</span>
                    </Button>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>

        {/* Card 3: Privacy & consent */}
        <Card className="space-y-4">
          <h2 className="font-serif text-xl text-ink">{COPY.newRun.card3Title}</h2>

          <div className="space-y-2">
            <label htmlFor={nameInputId} className="text-sm font-medium text-ink">
              {COPY.newRun.namesLabel}
            </label>
            <p className="text-xs text-muted">{COPY.newRun.namesHelper}</p>
            <div className="flex flex-col gap-2 sm:flex-row">
              <input
                id={nameInputId}
                type="text"
                value={nameDraft}
                maxLength={60}
                placeholder={COPY.newRun.namePlaceholder}
                onChange={(e) => setNameDraft(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    handleAddName();
                  }
                }}
                className="min-h-[40px] flex-1 rounded-button border border-rule bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent"
              />
              <Button variant="secondary" onClick={handleAddName}>
                {COPY.newRun.addNameButton}
              </Button>
            </div>
            {nameError ? (
              <p className="text-xs font-medium text-rejected" role="alert">
                {nameError}
              </p>
            ) : null}
            {namesToScrub.length > 0 ? (
              <ul className="flex flex-wrap gap-2 pt-1" aria-label="Names to scrub">
                {namesToScrub.map((name) => (
                  <li key={name}>
                    <button
                      type="button"
                      onClick={() =>
                        setNamesToScrub((prev) => prev.filter((item) => item !== name))
                      }
                      aria-label={`Remove scrub name ${name}`}
                      className="inline-flex min-h-[40px] items-center gap-1.5 rounded-button border border-rule bg-paper px-3 py-1 font-mono text-xs text-ink hover:bg-rejected-tint focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                    >
                      <span>{name}</span>
                      <X className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
                    </button>
                  </li>
                ))}
              </ul>
            ) : null}
          </div>

          <div className="space-y-2 border-t border-rule pt-4">
            <label className="flex cursor-pointer items-start gap-3">
              <input
                type="checkbox"
                checked={consent}
                onChange={(e) => {
                  setConsent(e.target.checked);
                  setConsentTouched(true);
                }}
                className="mt-1 h-5 w-5 shrink-0 accent-accent focus:outline-none focus:ring-2 focus:ring-accent"
              />
              <span className="text-sm text-ink">{COPY.newRun.consentLabel}</span>
            </label>
            {consentTouched && !consent ? (
              <p className="text-xs font-medium text-rejected" role="alert">
                {COPY.newRun.consentRequired}
              </p>
            ) : null}
            <div>
              <button
                type="button"
                onClick={() => setAiModalOpen(true)}
                className="min-h-[40px] rounded-button px-1 text-sm font-medium text-accent underline underline-offset-4 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
              >
                {COPY.newRun.learnResponsibleAi}
              </button>
            </div>
          </div>
        </Card>

        {coldStartVisible ? (
          <Banner variant="info" title="Connecting">
            {COPY.processing.coldStartNotice}
          </Banner>
        ) : null}

        {/* Submit bar with disabled Start + tooltip listing missing items */}
        <div className="relative flex flex-col gap-3 rounded-card border border-rule bg-surface p-5 shadow-subtle sm:flex-row sm:items-center sm:justify-between">
          <div id={tooltipId} role="status" aria-live="polite" className="text-sm text-muted">
            {missingRequirements.length > 0 ? (
              <div>
                <p className="font-medium text-ink">{COPY.newRun.missingPrefix}</p>
                <ul className="mt-1 list-disc pl-5 text-xs text-muted">
                  {missingRequirements.map((req) => (
                    <li key={req}>{req}</li>
                  ))}
                </ul>
              </div>
            ) : (
              <p className="font-medium tabular-nums text-verified">
                Ready to start ({readyCount} ready interviews)
              </p>
            )}
          </div>

          <div
            className="relative shrink-0"
            onMouseEnter={() => {
              if (!canStart) setShowTooltip(true);
            }}
            onMouseLeave={() => setShowTooltip(false)}
            onFocus={() => {
              if (!canStart) setShowTooltip(true);
            }}
            onBlur={() => setShowTooltip(false)}
          >
            <Button
              variant="primary"
              aria-disabled={!canStart}
              aria-describedby={tooltipId}
              disabled={!canStart}
              title={missingRequirements.join("; ") || COPY.newRun.startButton}
              onClick={() => void handleStartAnalysis()}
              className="w-full sm:w-auto"
            >
              {submitting ? COPY.newRun.startingButton : COPY.newRun.startButton}
            </Button>
            {showTooltip && missingRequirements.length > 0 ? (
              <div
                role="tooltip"
                className="absolute bottom-full right-0 z-20 mb-2 w-72 rounded-card border border-rule bg-ink p-3 text-xs text-surface shadow-subtle"
              >
                <p className="mb-1 font-semibold">{COPY.newRun.missingPrefix}</p>
                <ul className="list-disc space-y-0.5 pl-4">
                  {missingRequirements.map((req) => (
                    <li key={req}>{req}</li>
                  ))}
                </ul>
              </div>
            ) : null}
          </div>
        </div>
      </div>

      <ResponsibleAiModal open={aiModalOpen} onClose={() => setAiModalOpen(false)} />
    </AppShell>
  );
}
