import type { FullReportResponse } from "../types/report";

const PREFIX = "si_zhu_initial_report_";

/** 与路由 param、session key 统一（decode 避免极少见的编码不一致） */
export function normalizeReportId(reportId: string): string {
  try {
    return decodeURIComponent(String(reportId).trim());
  } catch {
    return String(reportId).trim();
  }
}

/** 刷新/新开会话时兜底：与根 provider 并存，由 InputView 在 create 成功后写入 */
export function storeInitialReport(reportId: string, data: FullReportResponse): void {
  const id = normalizeReportId(reportId);
  if (!id) return;
  try {
    sessionStorage.setItem(PREFIX + id, JSON.stringify(data));
  } catch {
    /* ignore */
  }
}

/** 读取 session 快照（不删除）；SPA 内优先用 reportCreateBootstrap.peekForReport */
export function readInitialReport(reportId: string): FullReportResponse | null {
  const id = normalizeReportId(reportId);
  if (!id) return null;
  try {
    const raw = sessionStorage.getItem(PREFIX + id);
    if (!raw) return null;
    const obj = JSON.parse(raw) as FullReportResponse;
    if (String(obj.reportId) !== id) return null;
    return obj;
  } catch {
    return null;
  }
}

/** 与后端数据对齐成功后调用，避免长期与 GET 不一致 */
export function clearInitialReport(reportId: string): void {
  const id = normalizeReportId(reportId);
  if (!id) return;
  try {
    sessionStorage.removeItem(PREFIX + id);
  } catch {
    /* ignore */
  }
}

/** 读取并移除（少用：优先 readInitialReport + clearInitialReport） */
export function takeInitialReport(reportId: string): FullReportResponse | null {
  const r = readInitialReport(reportId);
  if (r) clearInitialReport(reportId);
  return r;
}

/** 与 router.push 的 state 配合（SPA 内跳转时可用） */
export function readHistoryInitialReport(reportId: string): FullReportResponse | null {
  const id = normalizeReportId(reportId);
  if (!id) return null;
  try {
    const st = window.history.state as { initialReport?: FullReportResponse } | null;
    const r = st?.initialReport;
    if (r && String(r.reportId) === id) return r;
  } catch {
    /* ignore */
  }
  return null;
}
