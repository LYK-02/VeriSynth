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

export type HypothesisVerdict = "supported" | "contradicted" | "insufficient" | "mixed";
export type ClaimType = "pain" | "workaround" | "desire" | "objection" | "other";
export type ClaimStance = "support" | "contradict" | "neutral" | "soft_positive";
export type ThemeStatus = "proposed" | "approved" | "rejected" | "merged" | "split";

export interface ReviewRunSummary {
  id: string;
  state: RunState;
  version: number;
  total_interviewees: number;
  locked_at: string | null;
}

export interface HypothesisAudit {
  id: string;
  idx: number;
  text: string;
  verdict: HypothesisVerdict | string;
  support: number;
  contradict: number;
  soft: number;
  mixed: number;
  total: number;
}

export interface ReviewClaim {
  id: string;
  participant_id: string;
  type: ClaimType | string;
  summary: string;
  quote: string;
  start: number | null;
  end: number | null;
  hypothesis_id: string | null;
  stance: ClaimStance | string | null;
  context: string;
}

export interface ReviewTheme {
  id: string;
  title: string;
  description: string;
  status: ThemeStatus | string;
  origin: string;
  version: number;
  unique_participants: number;
  total_interviewees: number;
  share: number;
  weak: boolean;
  claims: ReviewClaim[];
}

export interface RejectedThemeSummary {
  id: string;
  title: string;
  version: number;
}

export interface UnverifiedClaim {
  id: string;
  participant_id: string;
  type: string;
  summary: string;
  quote: string;
  reason: string;
}

export interface ReviewPayload {
  run: ReviewRunSummary;
  hypotheses: HypothesisAudit[];
  themes: ReviewTheme[];
  rejected_themes: RejectedThemeSummary[];
  unverified: UnverifiedClaim[];
}

export type DecisionAction = "approve" | "reject" | "undo" | "propose";

export interface DecisionRequest {
  action: DecisionAction;
  expected_version: number;
  note?: string;
}

export interface MergeThemesRequest {
  theme_ids: string[];
  new_title: string;
  expected_versions: Record<string, number>;
  note?: string;
}

export interface SplitGroupInput {
  title: string;
  claim_ids: string[];
}

export interface SplitThemeRequest {
  groups: SplitGroupInput[];
  expected_version: number;
  note?: string;
}

export interface SplitThemeResponse {
  themes: ReviewTheme[];
}

export interface RenameThemeRequest {
  title: string;
  expected_version: number;
  note?: string;
}

export interface LockReviewRequest {
  expected_version?: number;
  note?: string;
}

export interface LockReviewResponse {
  run_id: string;
  state: RunState;
  locked_at: string;
  version: number;
}
