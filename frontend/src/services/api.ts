import type {
  FullGenerateRequest,
  FullReportResponse,
  GenerateReportRequest,
} from "../types/report";

/** 生产构建与后端同域托管时用相对路径，避免 127.0.0.1 与 localhost 混用触发 CORS */
const baseURL = (
  import.meta.env.VITE_API_BASE_URL ??
  (import.meta.env.PROD ? "" : "http://localhost:8000")
).replace(/\/$/, "");

const DEFAULT_TIMEOUT_MS = 30_000;

/** 与页面 catch 配合，展示 FastAPI `detail` 等 */
export class ApiRequestError extends Error {
  readonly status: number;
  readonly detail?: string;

  constructor(status: number, message: string, detail?: string) {
    super(message);
    this.name = "ApiRequestError";
    this.status = status;
    this.detail = detail;
  }
}

function joinUrl(path: string): string {
  return `${baseURL}${path.startsWith("/") ? path : `/${path}`}`;
}

function formatDetail(raw: unknown): string | undefined {
  if (raw == null) return undefined;
  if (typeof raw === "string") return raw;
  if (Array.isArray(raw)) {
    return raw
      .map((item) => {
        if (item && typeof item === "object" && "msg" in item) {
          return String((item as { msg: unknown }).msg);
        }
        return typeof item === "string" ? item : JSON.stringify(item);
      })
      .join("；");
  }
  return typeof raw === "object" ? JSON.stringify(raw) : String(raw);
}

async function readBody(res: Response): Promise<unknown> {
  const text = await res.text();
  if (!text) return null;
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return text;
  }
}

async function request<T>(path: string, init?: RequestInit, timeoutMs: number = DEFAULT_TIMEOUT_MS): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    const headers = new Headers(init?.headers);
    if (!headers.has("Accept")) {
      headers.set("Accept", "application/json");
    }
    if (init?.body != null && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
    const res = await fetch(joinUrl(path), {
      ...init,
      headers,
      signal: controller.signal,
    });
    const body = await readBody(res);
    if (!res.ok) {
      const detailRaw =
        body && typeof body === "object" && body !== null && "detail" in body
          ? (body as { detail: unknown }).detail
          : body;
      const detail = formatDetail(detailRaw);
      throw new ApiRequestError(res.status, detail || res.statusText, detail);
    }
    return body as T;
  } catch (err) {
    if (err instanceof ApiRequestError) throw err;
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiRequestError(0, "请求超时", "请求超时");
    }
    if (err instanceof Error && err.name === "AbortError") {
      throw new ApiRequestError(0, "请求超时", "请求超时");
    }
    throw err;
  } finally {
    window.clearTimeout(timer);
  }
}

export async function healthCheck(): Promise<{ status: string }> {
  return request<{ status: string }>("/api/health", { method: "GET" });
}

/** 创建完整报告：四柱由后端计算；可选 `ziwei` 为前端 iztro 排出的紫微 JSON，落盘供展示与 LLM */
export async function createReport(payload: FullGenerateRequest): Promise<FullReportResponse> {
  return request<FullReportResponse>("/api/report/create", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** 按报告 ID 拉取已持久化的完整数据（用于刷新页面） */
export async function getReportById(reportId: string): Promise<FullReportResponse> {
  return request<FullReportResponse>(`/api/report/by-id/${encodeURIComponent(reportId)}`, {
    method: "GET",
  });
}

/** 按需启动人生 K 线（DeepSeek）；成功后轮询 getReportById 直至 chartPoints 有数据或 klineStatus=error */
export async function startReportKline(
  reportId: string,
): Promise<{ status: string; detail?: string }> {
  return request<{ status: string; detail?: string }>(
    `/api/report/by-id/${encodeURIComponent(reportId)}/kline`,
    { method: "POST" },
  );
}

/** 按需启动命理师专业分析（DeepSeek）；轮询 getReportById 直至 proAnalysisStatus=done|error */
export async function startReportProAnalysis(
  reportId: string,
): Promise<{ status: string; detail?: string }> {
  return request<{ status: string; detail?: string }>(
    `/api/report/by-id/${encodeURIComponent(reportId)}/pro-analysis`,
    { method: "POST" },
  );
}

/** 仅四柱等核心 JSON（调试用）；请求体不含 `ziwei`，与「创建完整报告」不同 */
export async function generateReport(payload: GenerateReportRequest): Promise<Record<string, unknown>> {
  return request<Record<string, unknown>>("/api/report/generate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export interface ReverseFromPillarsMatch {
  solarYear: number;
  solarMonth: number;
  solarDay: number;
  solarHour: number;
  solarMinute: number;
  solarText: string;
  lunar: Record<string, string>;
  四柱: Record<string, string>;
}

export interface ReverseFromPillarsResponse {
  matches: ReverseFromPillarsMatch[];
  hint: string | null;
  yearsSearched: number[];
}

/** 四柱 + 公历出生年反推时刻（服务端枚举，可能需数秒） */
export async function reverseFromPillars(payload: {
  birth_year: number;
  年柱: string;
  月柱: string;
  日柱: string;
  时柱: string;
  use_lunar: boolean;
  expand_adjacent_years: boolean;
}): Promise<ReverseFromPillarsResponse> {
  return request<ReverseFromPillarsResponse>(
    "/api/bazi/reverse-from-pillars",
    { method: "POST", body: JSON.stringify(payload) },
    60_000,
  );
}
