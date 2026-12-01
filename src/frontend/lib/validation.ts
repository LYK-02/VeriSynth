/** Client-side UX validation mirroring docs/design/VALIDATION_RULES.md. */

import type { LocalDraftInterview } from "./types";

export const MIN_HYPOTHESES = 1;
export const MAX_HYPOTHESES = 3;
export const MIN_HYPOTHESIS_CHARS = 10;
export const MAX_HYPOTHESIS_CHARS = 240;

export const MIN_THEME_TITLE_CHARS = 3;
export const MAX_THEME_TITLE_CHARS = 80;
export const MAX_DECISION_NOTE_CHARS = 280;

export const MAX_NAMES_TO_SCRUB = 30;
export const MIN_NAME_CHARS = 2;
export const MAX_NAME_CHARS = 60;

export const MIN_READY_INTERVIEWS = 5;
export const MAX_INTERVIEWS = 25;
export const MIN_READY_WORDS = 150;
export const MAX_TEXT_WORDS = 20_000;
export const MAX_TEXT_BYTES = 1_048_576;
export const MAX_AUDIO_BYTES = 25 * 1024 * 1024;

export const ALLOWED_EXTENSIONS = [".txt", ".vtt", ".md"] as const;
export const ALLOWED_AUDIO_EXTENSIONS = [".mp3", ".wav", ".m4a"] as const;
const PARTICIPANT_LABEL_RE = /^[A-Za-z0-9][A-Za-z0-9 _.-]{0,19}$/;

export function countWords(text: string): number {
  const trimmed = text.trim();
  if (!trimmed) return 0;
  return trimmed.split(/\s+/).length;
}

export function validateHypothesisText(
  raw: string,
  allHypotheses: string[],
  selfIndex: number,
): string | null {
  const trimmed = raw.trim().replace(/\s+/g, " ");
  if (trimmed.length < MIN_HYPOTHESIS_CHARS || trimmed.length > MAX_HYPOTHESIS_CHARS) {
    return `Must be ${MIN_HYPOTHESIS_CHARS}-${MAX_HYPOTHESIS_CHARS} characters.`;
  }
  const low = trimmed.toLowerCase();
  const isDuplicate = allHypotheses.some(
    (other, idx) => idx !== selfIndex && other.trim().replace(/\s+/g, " ").toLowerCase() === low,
  );
  if (isDuplicate) {
    return "Duplicate hypothesis.";
  }
  return null;
}

export function validateParticipantLabel(
  raw: string,
  allLabels: string[],
  selfIndex: number,
): string | null {
  const trimmed = raw.trim();
  if (!PARTICIPANT_LABEL_RE.test(trimmed)) {
    return "Use 1-20 letters, digits, spaces, '.', '_', or '-'.";
  }
  const low = trimmed.toLowerCase();
  const dup = allLabels.some(
    (other, idx) => idx !== selfIndex && other.trim().toLowerCase() === low,
  );
  if (dup) {
    return `Label "${trimmed}" is already used.`;
  }
  return null;
}

export function validateScrubName(raw: string, existing: string[]): string | null {
  if (existing.length >= MAX_NAMES_TO_SCRUB) {
    return `Maximum ${MAX_NAMES_TO_SCRUB} names allowed.`;
  }
  const trimmed = raw.trim().replace(/\s+/g, " ");
  if (trimmed.length < MIN_NAME_CHARS || trimmed.length > MAX_NAME_CHARS) {
    return `Name must be ${MIN_NAME_CHARS}-${MAX_NAME_CHARS} characters.`;
  }
  if (existing.some((item) => item.toLowerCase() === trimmed.toLowerCase())) {
    return `"${trimmed}" is already listed.`;
  }
  return null;
}

export function getExtension(filename: string): string {
  const idx = filename.lastIndexOf(".");
  return idx >= 0 ? filename.slice(idx).toLowerCase() : "";
}

export function isLikelyBinaryBytes(bytes: Uint8Array): boolean {
  if (bytes.length === 0) return false;
  const sample = bytes.subarray(0, 4096);
  let controlCount = 0;
  for (let i = 0; i < sample.length; i += 1) {
    const b = sample[i];
    if (b === 0) return true;
    if (b < 32 && b !== 9 && b !== 10 && b !== 12 && b !== 13) {
      controlCount += 1;
    }
  }
  return controlCount / sample.length > 0.05;
}

export function isLikelyAudioBytes(bytes: Uint8Array, ext: string): boolean {
  if (bytes.length < 12) return false;
  if (ext === ".wav") {
    return (
      bytes[0] === 0x52 &&
      bytes[1] === 0x49 &&
      bytes[2] === 0x46 &&
      bytes[3] === 0x46 &&
      bytes[8] === 0x57 &&
      bytes[9] === 0x41 &&
      bytes[10] === 0x56 &&
      bytes[11] === 0x45
    );
  }
  if (ext === ".mp3") {
    const hasId3 = bytes[0] === 0x49 && bytes[1] === 0x44 && bytes[2] === 0x33;
    const hasSync = bytes[0] === 0xff && (bytes[1] & 0xe0) === 0xe0;
    return hasId3 || hasSync;
  }
  if (ext === ".m4a") {
    return bytes[4] === 0x66 && bytes[5] === 0x74 && bytes[6] === 0x79 && bytes[7] === 0x70;
  }
  return false;
}

export function nextDefaultParticipantLabel(items: LocalDraftInterview[]): string {
  const used = new Set(items.map((item) => item.participantLabel.trim().toUpperCase()));
  let idx = 1;
  while (true) {
    const candidate = `P${String(idx).padStart(2, "0")}`;
    if (!used.has(candidate)) return candidate;
    idx += 1;
  }
}

export function collectMissingStartRequirements(params: {
  hypotheses: string[];
  interviews: LocalDraftInterview[];
  consent: boolean;
}): string[] {
  const missing: string[] = [];
  const { hypotheses, interviews, consent } = params;

  const hasInvalidHypothesis =
    hypotheses.length < MIN_HYPOTHESES ||
    hypotheses.length > MAX_HYPOTHESES ||
    hypotheses.some((h, idx) => validateHypothesisText(h, hypotheses, idx) !== null);
  if (hasInvalidHypothesis) {
    missing.push("Enter 1-3 valid unique hypotheses (10-240 chars each)");
  }

  const nonErrorInterviews = interviews.filter((i) => i.status !== "error");
  const readyCount = nonErrorInterviews.filter(
    (i) => i.status === "ready" || i.status === "pending",
  ).length;
  if (readyCount < MIN_READY_INTERVIEWS) {
    const needed = MIN_READY_INTERVIEWS - readyCount;
    missing.push(
      `Add ${needed} more ready interview${needed === 1 ? "" : "s"} (${readyCount} of ${MIN_READY_INTERVIEWS} minimum, >=150 words each)`,
    );
  }
  if (nonErrorInterviews.length > MAX_INTERVIEWS) {
    missing.push(`Keep total interviews at or below ${MAX_INTERVIEWS}`);
  }
  const labels = nonErrorInterviews.map((i) => i.participantLabel);
  if (labels.some((lbl, idx) => validateParticipantLabel(lbl, labels, idx) !== null)) {
    missing.push("Fix duplicate or invalid participant labels");
  }
  if (interviews.some((i) => i.status === "error")) {
    missing.push("Remove failed interview files");
  }
  if (!consent) {
    missing.push("Tick the privacy consent checkbox");
  }
  return missing;
}
