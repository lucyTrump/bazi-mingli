import { shallowRef, type InjectionKey } from "vue";
import type { FullReportResponse } from "../types/report";
import { normalizeReportId } from "../utils/reportInitial";

/**
 * 根组件 provide：保存「刚创建的」完整报告响应，避免路由切换后丢失。
 * 刷新页面后 provider 会重建，此时可依赖 sessionStorage（InputView 仍会写入）。
 */
export interface ReportCreateBootstrap {
  setFromCreate(data: FullReportResponse): void;
  peekForReport(reportId: string): FullReportResponse | null;
  clearForReport(reportId: string): void;
}

export const reportCreateBootstrapKey: InjectionKey<ReportCreateBootstrap> =
  Symbol("reportCreateBootstrap");

export function createReportCreateBootstrap(): ReportCreateBootstrap {
  const pending = shallowRef(new Map<string, FullReportResponse>());

  return {
    setFromCreate(data) {
      const id = normalizeReportId(String(data.reportId));
      if (!id) return;
      const next = new Map(pending.value);
      next.set(id, data);
      pending.value = next;
    },
    peekForReport(reportId) {
      const id = normalizeReportId(reportId);
      if (!id) return null;
      return pending.value.get(id) ?? null;
    },
    clearForReport(reportId) {
      const id = normalizeReportId(reportId);
      if (!id) return;
      if (!pending.value.has(id)) return;
      const next = new Map(pending.value);
      next.delete(id);
      pending.value = next;
    },
  };
}
