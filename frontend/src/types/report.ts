export type InputMode = "按阳历" | "按阴历";
export type Gender = "男" | "女";

export interface GenerateReportRequest {
  input_mode: InputMode;
  gender: Gender;
  use_lunar: boolean;
  current_year?: number | null;
  /** 前端 iztro 紫微本命盘，可选 */
  ziwei?: Record<string, unknown>;
  solar?: {
    year: number;
    month: number;
    day: number;
    hour: number;
    minute: number;
  };
  lunar?: {
    year: number;
    month: number;
    day: number;
    leap_month: boolean;
    shi_chen_label: string;
  };
}

/** 与后端 FullGenerateRequest 一致：在表单请求体上增加 guestId */
export interface FullGenerateRequest extends GenerateReportRequest {
  guestId: string;
}

/** 与后端 backend/core/si_zhu_ten_gods.build_si_zhu_shi_shen_bundle 单柱结构一致 */
export interface ZangGanShiShenItem {
  干: string;
  十神: string;
}

export interface PillarShiShenBundle {
  干支: string;
  天干十神: string;
  地支十神: string;
  藏干: ZangGanShiShenItem[];
}

/** 吉神项：整柱字符串（多从地支论，标在支下）或 { 柱, 位 }（天德/月德等标明干、支） */
export type JiShenListItem = string | { 柱: string; 位?: "干" | "支" };

/** 与后端 backend/core/shensha.run_all_shensha 返回结构一致 */
export interface ShenShaReport {
  吉神?: Record<string, JiShenListItem[]>;
  凶煞?: Record<string, string[] | Record<string, unknown>>;
  空亡?: {
    空亡地支?: string[];
    命局逢空?: string[];
  };
}

/** 大模型任务流式进度（与后端 guest 报告 JSON 字段一致） */
export interface LlmTaskProgress {
  phase?: string;
  chars?: number;
  round?: number;
  max_rounds?: number;
  updatedAt?: string;
}

/** 与后端 FullReportResponse 一致 */
export interface FullReportResponse {
  reportId: string;
  guestId: string;
  createdAt: string;
  status?: "pending" | "done" | "error";
  error?: string | null;
  input: Record<string, unknown>;
  core: {
    四柱: Record<string, string>;
    /** 年柱/月柱/日柱/时柱 -> 纳音名 */
    四柱纳音?: Record<string, string>;
    日主: string;
    神煞?: ShenShaReport;
    输入?: Record<string, unknown>;
    命宫?: string;
    命宫简述?: string;
    大运?: Array<Record<string, unknown>>;
    大运逐年分析?: Record<string, Array<Record<string, unknown>>>;
    /** 天干/地支/藏干十神，与四柱一并由服务端计算 */
    四柱十神?: Record<string, PillarShiShenBundle>;
    格局?: string;
    旺衰?: string;
    旺衰得分?: number;
    用神?: string;
    八字刑冲合害?: string;
    地支刑冲合害破?: string;
  };
  reportText: string;
  luckYears: Array<Record<string, unknown>>;
  chartPoints: Array<Record<string, unknown>>;
  klineStatus?: "idle" | "pending" | "done" | "error";
  klineError?: string | null;
  proAnalysisStatus?: "idle" | "pending" | "done" | "error";
  proAnalysisText?: string;
  proAnalysisError?: string | null;
  proAnalysisProgress?: LlmTaskProgress | null;
  ziwei?: Record<string, unknown> | null;
  ziweiPromptText?: string;
  klineProgress?: LlmTaskProgress | null;
}
