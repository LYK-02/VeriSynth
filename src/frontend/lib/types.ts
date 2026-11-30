/** Strict TypeScript API mirrors for docs/architecture/API_SPECIFICATION.md. */

export type RunState =
  | "created"
  | "ingesting"
  | "scrubbing"
  | "transcribing"
  | "extracting"
  | "verifying"
  | "clustering"
  | "awaiting_review"
  | "locked"
  | "generating_brief"
  | "complete"
  | "failed_retryable"
  | "failed_final"
  | "expired"
  | "deleted";

export type PipelineStage = "ingest" | "scrub" | "transcribe" | "extract" | "verify" | "cluster";

export type ErrorCode =
  | "VALIDATION_ERROR"
  | "CONSENT_REQUIRED"
  | "FILE_TYPE"
  | "FILE_TOO_LARGE"
  | "LIMIT_INTERVIEWS"
  | "NOT_ENOUGH_INTERVIEWS"
  | "RUN_NOT_FOUND"
  | "RUN_EXPIRED"
  | "RUN_STARTED"
  | "ALREADY_STARTED"
  | "NOT_READY"
  | "NOT_LOCKED"
  | "VERSION_CONFLICT"
  | "UNDECIDED_THEMES"
  | "MERGE_INVALID"
  | "SPLIT_INVALID"
  | "THEME_NOT_ACTIVE"
  | "PROVIDER_UNAVAILABLE"
  | "RATE_LIMITED"
  | "INTERRUPTED"
  | "DEMO_DISABLED"
  | "INTERNAL";

export interface ApiErrorEnvelope {
  error: {
    code: ErrorCode | string;
    message: string;
    retryable: boolean;
  };
}

export interface ProviderHealthFlags {
  gemini: boolean;
  groq: boolean;
  nvidia: boolean;
  openrouter: boolean;
  ollama: boolean;
}

export interface HealthResponse {
  status: string;
  providers: ProviderHealthFlags;
  version: string;
}

export interface CreateRunRequest {
  hypotheses: string[];
  consent: boolean;
  names_to_scrub?: string[];
}

export interface CreateRunResponse {
  run_id: string;
  token: string;
}

export interface UploadInterviewResponse {
  interview_id: string;
  participant_id: string;
  word_count: number;
  status: "ready" | "too_short" | "failed" | "pending";
  warnings: string[];
}

export interface StartRunResponse {
  run_id: string;
  state: RunState;
}

export interface RetryRunResponse {
  run_id: string;
  state: RunState;
  resume_stage: PipelineStage | string;
}

export interface RunEvent {
  id: number;
  run_id: string;
  stage: string;
  level: "info" | "warning" | "error" | string;
  message: string;
  provider: string | null;
  created_at: string;
}

export interface RunStatusCounts {
  interviews_total: number;
  ready_interviews: number;
  too_short_interviews: number;
  claims_total: number;
  verified_claims: number;
  unverified_claims: number;
  active_themes: number;
}

export interface RunStatusResponse {
  run_id: string;
  state: RunState;
  stage: string | null;
  failed_stage: string | null;
  error_code: string | null;
  progress: number;
  provider: string | null;
  version: number;
  is_demo: boolean;
  counts: RunStatusCounts;
  events: RunEvent[];
}

export interface LocalDraftInterview {
  localId: string;
  participantLabel: string;
  sourceType: "file" | "paste";
  originalName: string;
  wordCount: number;
  status: "ready" | "too_short" | "error" | "uploading";
  errorMessage?: string;
  warnings: string[];
  file?: File;
  pastedText?: string;
  contentHash?: string;
}
