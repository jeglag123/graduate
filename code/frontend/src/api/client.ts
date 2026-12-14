import type {
  CapabilitiesResponse,
  HealthResponse,
  JobResponse,
  SearchRequestPayload,
  SearchResult,
} from "../types/api";

interface ErrorDetail {
  code?: string;
  message?: string;
  errors?: Array<{ field?: string; message?: string }>;
}

interface ErrorPayload {
  detail?: string | ErrorDetail;
}

export interface ReportDownload {
  blob: Blob;
  filename: string;
}

export interface HealthSnapshot {
  health: HealthResponse;
  serverDate: string | null;
  requestedAt: number;
  receivedAt: number;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly fieldErrors?: Record<string, string>;

  constructor(
    message: string,
    options: {
      status: number;
      code?: string;
      fieldErrors?: Record<string, string>;
    },
  ) {
    super(message);
    this.name = "ApiError";
    this.status = options.status;
    this.code = options.code ?? "request_failed";
    this.fieldErrors = options.fieldErrors;
  }

  get isNetworkError(): boolean {
    return this.status === 0;
  }
}

export const api = {
  health(signal?: AbortSignal): Promise<HealthResponse> {
    return requestJson<HealthResponse>("/api/health", { signal });
  },

  async healthSnapshot(signal?: AbortSignal): Promise<HealthSnapshot> {
    const requestedAt = Date.now();
    const result = await requestJsonResponse<HealthResponse>(
      "/api/health",
      { signal },
    );
    return {
      health: result.data,
      serverDate: result.response.headers.get("date"),
      requestedAt,
      receivedAt: Date.now(),
    };
  },

  capabilities(signal?: AbortSignal): Promise<CapabilitiesResponse> {
    return requestJson<CapabilitiesResponse>("/api/capabilities", {
      signal,
    });
  },

  createSearch(payload: SearchRequestPayload): Promise<JobResponse> {
    return requestJson<JobResponse>("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  createDemo(): Promise<JobResponse> {
    return requestJson<JobResponse>("/api/demo", { method: "POST" });
  },

  getJob(jobId: string, signal?: AbortSignal): Promise<JobResponse> {
    return requestJson<JobResponse>(`/api/jobs/${jobId}`, { signal });
  },

  getResult(jobId: string, signal?: AbortSignal): Promise<SearchResult> {
    return requestJson<SearchResult>(`/api/jobs/${jobId}/result`, { signal });
  },

  cancelJob(jobId: string): Promise<JobResponse> {
    return requestJson<JobResponse>(`/api/jobs/${jobId}/cancel`, {
      method: "POST",
    });
  },

  retryFailedSources(jobId: string): Promise<JobResponse> {
    return requestJson<JobResponse>(
      `/api/jobs/${jobId}/retry-failed`,
      { method: "POST" },
    );
  },

  downloadReport(
    jobId: string,
    format: "md" | "csv",
  ): Promise<ReportDownload> {
    return requestReport(jobId, format);
  },
};

function reportUrl(jobId: string, format: "md" | "csv"): string {
  return `/api/jobs/${encodeURIComponent(jobId)}/report?format=${format}`;
}

export function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}

async function requestReport(
  jobId: string,
  format: "md" | "csv",
): Promise<ReportDownload> {
  let response: Response;
  try {
    response = await fetch(reportUrl(jobId, format), {
      headers: {
        Accept:
          format === "md"
            ? "text/markdown,text/plain"
            : "text/csv,text/plain",
      },
    });
  } catch {
    throw new ApiError(
      "无法连接本地 API，报告尚未下载。请确认后端仍在运行。",
      { status: 0, code: "network_error" },
    );
  }

  if (!response.ok) {
    const detail = extractDetail(await readJson(response));
    throw new ApiError(
      detail.message ?? `报告下载失败（HTTP ${response.status}）`,
      {
        status: response.status,
        code: detail.code,
      },
    );
  }

  return {
    blob: await response.blob(),
    filename:
      filenameFromDisposition(
        response.headers.get("content-disposition"),
      ) ?? `research-atlas-report.${format}`,
  };
}

async function requestJson<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const result = await requestJsonResponse<T>(path, init);
  return result.data;
}

async function requestJsonResponse<T>(
  path: string,
  init: RequestInit = {},
): Promise<{ data: T; response: Response }> {
  let response: Response;
  try {
    response = await fetch(path, {
      ...init,
      headers: {
        Accept: "application/json",
        ...init.headers,
      },
    });
  } catch (error) {
    if (isAbortError(error)) {
      throw error;
    }
    throw new ApiError(
      "无法连接本地 API。请确认后端已在 127.0.0.1:8000 启动。",
      { status: 0, code: "network_error" },
    );
  }

  const payload = await readJson(response);
  if (!response.ok) {
    const detail = extractDetail(payload);
    throw new ApiError(
      detail.message ?? `请求失败（HTTP ${response.status}）`,
      {
        status: response.status,
        code: detail.code,
        fieldErrors: detail.fieldErrors,
      },
    );
  }
  return {
    data: payload as T,
    response,
  };
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

function extractDetail(payload: unknown): {
  code?: string;
  message?: string;
  fieldErrors?: Record<string, string>;
} {
  if (!payload || typeof payload !== "object") {
    return {};
  }
  const detail = (payload as ErrorPayload).detail;
  if (typeof detail === "string") {
    return { message: detail };
  }
  if (!detail || typeof detail !== "object") {
    return {};
  }
  const fieldErrors: Record<string, string> = {};
  for (const item of detail.errors ?? []) {
    if (item.field && item.message) {
      fieldErrors[item.field] = item.message;
    }
  }
  return {
    code: detail.code,
    message: detail.message,
    fieldErrors:
      Object.keys(fieldErrors).length > 0 ? fieldErrors : undefined,
  };
}

function filenameFromDisposition(value: string | null): string | null {
  if (!value) {
    return null;
  }
  const encoded = /filename\*=utf-8''([^;]+)/i.exec(value)?.[1];
  if (encoded) {
    try {
      return decodeURIComponent(encoded.replace(/^"|"$/g, ""));
    } catch {
      return encoded.replace(/^"|"$/g, "");
    }
  }
  return /filename="?([^";]+)"?/i.exec(value)?.[1] ?? null;
}
