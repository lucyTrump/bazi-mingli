/** 四柱预测侧栏表单状态（与 GenerateReportRequest 字段对应） */
export interface BaziPredictFormState {
  input_mode: "按阳历" | "按阴历";
  gender: "男" | "女";
  use_lunar: boolean;
  solar_date: string;
  solar_time: string;
  lunar_year: number;
  lunar_month: number;
  lunar_day: number;
  leap_month: boolean;
  shi_chen_label: string;
}
