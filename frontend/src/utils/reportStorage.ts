const LAST_REPORT_KEY = "si_zhu_last_report_id_v1";

export function rememberLastReportId(reportId: string): void {
  try {
    sessionStorage.setItem(LAST_REPORT_KEY, reportId);
  } catch {
    /* ignore */
  }
}

export function getLastReportId(): string | null {
  try {
    return sessionStorage.getItem(LAST_REPORT_KEY);
  } catch {
    return null;
  }
}
