/** Typed API client mirroring docs/architecture/API_SPECIFICATION.md; tokens in sessionStorage only. */

import type {
  ApiErrorEnvelope,
  AuditLogResponse,
  CreateRunRequest,
  CreateRunResponse,
  DecisionBriefPayload,
  DecisionRequest,
  HealthResponse,
  LockReviewRequest,
  LockReviewResponse,
  MergeThemesRequest,
  RenameThemeRequest,
  RetryRunResponse,
  ReviewPayload,
  ReviewTheme,
  RunStatusResponse,
  SplitThemeRequest,
  SplitThemeResponse,
  StartRunResponse,
  UploadInterviewResponse,
} from "./types";

const SESSION_TOKEN_PREFIX = "verisynth_run_token:";

function encodeSegment(value: string): string {
  return encodeURIComponent(value.trim());
}

export function createIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `idem-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export function getApiBase(): string {
  const raw = (process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000").trim();
  return raw.replace(/^['"]+|['"]+$/g, "").replace(/\/+$/, "");
}

export class ApiClientError extends Error {
  readonly code: string;
  readonly retryable: boolean;
  readonly status: number;

  constructor(code: string, message: string, retryable: boolean, status: number) {
    super(message);
    this.name = "ApiClientError";
    this.code = code;
    this.retryable = retryable;
    this.status = status;
  }
}

export function saveRunToken(runId: string, token: string): void {
  if (typeof window === "undefined" || !runId || !token) return;
  window.sessionStorage.setItem(`${SESSION_TOKEN_PREFIX}${runId}`, token);
}

export function readRunToken(runId: string): string | null {
  if (typeof window === "undefined" || !runId) return null;
  return window.sessionStorage.getItem(`${SESSION_TOKEN_PREFIX}${runId}`);
}

export function clearRunToken(runId: string): void {
  if (typeof window === "undefined" || !runId) return;
  window.sessionStorage.removeItem(`${SESSION_TOKEN_PREFIX}${runId}`);
}

async function parseErrorResponse(res: Response): Promise<never> {
  let code = "INTERNAL";
  let message = `Request failed (${res.status}).`;
  let retryable = res.status >= 500 || res.status === 429;
  try {
    const data = (await res.json()) as Partial<ApiErrorEnvelope>;
    if (data?.error) {
      code = data.error.code || code;
      message = data.error.message || message;
      retryable = Boolean(data.error.retryable);
    }
  } catch {
    // Non-JSON upstream error: keep plain generic message without exposing internals.
  }
  throw new ApiClientError(code, message, retryable, res.status);
}

async function requestJson<T>(
  path: string,
  options: {
    method?: string;
    token?: string | null;
    body?: unknown;
    formData?: FormData;
    idempotencyKey?: string;
  } = {},
): Promise<T> {
  const headers: Record<string, string> = {};
  if (options.token) {
    headers["X-Run-Token"] = options.token;
  }
  if (options.idempotencyKey) {
    headers["Idempotency-Key"] = options.idempotencyKey;
  }
  let requestBody: BodyInit | undefined;
  if (options.formData) {
    requestBody = options.formData;
  } else if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
    requestBody = JSON.stringify(options.body);
  }

  const res = await fetch(`${getApiBase()}/api${path}`, {
    method: options.method ?? "GET",
    headers,
    body: requestBody,
  });

  if (!res.ok) {
    return parseErrorResponse(res);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

export function getHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/health");
}

export async function createRun(payload: CreateRunRequest): Promise<CreateRunResponse> {
  const created = await requestJson<CreateRunResponse>("/runs", {
    method: "POST",
    body: payload,
  });
  saveRunToken(created.run_id, created.token);
  return created;
}

export function uploadInterviewFile(
  runId: string,
  token: string,
  file: File,
  participantLabel: string,
): Promise<UploadInterviewResponse> {
  const formData = new FormData();
  formData.append("file", file);
  if (participantLabel.trim()) {
    formData.append("participant_label", participantLabel.trim());
  }
  return requestJson<UploadInterviewResponse>(`/runs/${encodeSegment(runId)}/interviews`, {
    method: "POST",
    token,
    formData,
  });
}

export function uploadInterviewPaste(
  runId: string,
  token: string,
  pastedText: string,
  participantLabel: string,
  originalName = "pasted_notes.txt",
): Promise<UploadInterviewResponse> {
  return requestJson<UploadInterviewResponse>(`/runs/${encodeSegment(runId)}/interviews`, {
    method: "POST",
    token,
    body: {
      pasted_text: pastedText,
      participant_label: participantLabel.trim() || undefined,
      original_name: originalName,
    },
  });
}

export function deleteInterview(runId: string, token: string, interviewId: string): Promise<void> {
  return requestJson<void>(
    `/runs/${encodeSegment(runId)}/interviews/${encodeSegment(interviewId)}`,
    {
      method: "DELETE",
      token,
    },
  );
}

export function startRun(runId: string, token: string): Promise<StartRunResponse> {
  return requestJson<StartRunResponse>(`/runs/${encodeSegment(runId)}/start`, {
    method: "POST",
    token,
  });
}

export function getRunStatus(runId: string, token: string): Promise<RunStatusResponse> {
  return requestJson<RunStatusResponse>(`/runs/${encodeSegment(runId)}`, {
    method: "GET",
    token,
  });
}

export function retryRun(runId: string, token: string): Promise<RetryRunResponse> {
  return requestJson<RetryRunResponse>(`/runs/${encodeSegment(runId)}/retry`, {
    method: "POST",
    token,
  });
}

export async function deleteRun(runId: string, token: string): Promise<void> {
  await requestJson<void>(`/runs/${encodeSegment(runId)}`, {
    method: "DELETE",
    token,
  });
  clearRunToken(runId);
}

export async function startBenchmarkDemo(): Promise<CreateRunResponse> {
  const created = await requestJson<CreateRunResponse>("/demo/benchmark", {
    method: "POST",
  });
  saveRunToken(created.run_id, created.token);
  return created;
}

export function getReviewPayload(runId: string, token: string): Promise<ReviewPayload> {
  return requestJson<ReviewPayload>(`/runs/${encodeSegment(runId)}/review`, {
    method: "GET",
    token,
  });
}

export function decideTheme(
  runId: string,
  token: string,
  themeId: string,
  payload: DecisionRequest,
  idempotencyKey?: string,
): Promise<ReviewTheme> {
  return requestJson<ReviewTheme>(
    `/runs/${encodeSegment(runId)}/themes/${encodeSegment(themeId)}/decision`,
    {
      method: "POST",
      token,
      body: payload,
      idempotencyKey: idempotencyKey ?? createIdempotencyKey(),
    },
  );
}

export function mergeThemes(
  runId: string,
  token: string,
  payload: MergeThemesRequest,
  idempotencyKey?: string,
): Promise<ReviewTheme> {
  return requestJson<ReviewTheme>(`/runs/${encodeSegment(runId)}/themes/merge`, {
    method: "POST",
    token,
    body: payload,
    idempotencyKey: idempotencyKey ?? createIdempotencyKey(),
  });
}

export function splitTheme(
  runId: string,
  token: string,
  themeId: string,
  payload: SplitThemeRequest,
  idempotencyKey?: string,
): Promise<SplitThemeResponse> {
  return requestJson<SplitThemeResponse>(
    `/runs/${encodeSegment(runId)}/themes/${encodeSegment(themeId)}/split`,
    {
      method: "POST",
      token,
      body: payload,
      idempotencyKey: idempotencyKey ?? createIdempotencyKey(),
    },
  );
}

export function renameTheme(
  runId: string,
  token: string,
  themeId: string,
  payload: RenameThemeRequest,
  idempotencyKey?: string,
): Promise<ReviewTheme> {
  return requestJson<ReviewTheme>(
    `/runs/${encodeSegment(runId)}/themes/${encodeSegment(themeId)}`,
    {
      method: "PATCH",
      token,
      body: payload,
      idempotencyKey: idempotencyKey ?? createIdempotencyKey(),
    },
  );
}

export function lockReview(
  runId: string,
  token: string,
  payload: LockReviewRequest = {},
  idempotencyKey?: string,
): Promise<LockReviewResponse> {
  return requestJson<LockReviewResponse>(`/runs/${encodeSegment(runId)}/lock`, {
    method: "POST",
    token,
    body: payload,
    idempotencyKey: idempotencyKey ?? createIdempotencyKey(),
  });
}

export function getBriefJson(runId: string, token: string): Promise<DecisionBriefPayload> {
  return requestJson<DecisionBriefPayload>(`/runs/${encodeSegment(runId)}/brief?format=json`, {
    method: "GET",
    token,
  });
}

export async function fetchBriefMarkdown(runId: string, token: string): Promise<string> {
  const res = await fetch(`${getApiBase()}/api/runs/${encodeSegment(runId)}/brief?format=md`, {
    method: "GET",
    headers: {
      "X-Run-Token": token,
    },
  });
  if (!res.ok) {
    return parseErrorResponse(res);
  }
  return res.text();
}

export function getAuditLog(
  runId: string,
  token: string,
  limit = 100,
  offset = 0,
): Promise<AuditLogResponse> {
  return requestJson<AuditLogResponse>(
    `/runs/${encodeSegment(runId)}/audit?limit=${limit}&offset=${offset}`,
    {
      method: "GET",
      token,
    },
  );
}
