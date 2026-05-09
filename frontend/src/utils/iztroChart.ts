import { astro } from "iztro";
import { SHI_CHEN_OPTIONS } from "../constants/baziUi";

/** iztro：0=早子 00:00–01:00 … 11=亥 12=晚子 23:00–24:00 */
export function solarMinutesToTimeIndex(hour: number, minute: number): number {
  const t = hour * 60 + minute;
  if (t >= 1380) return 12;
  if (t < 60) return 0;
  return Math.floor((t - 60) / 120) + 1;
}

/** 与后端 SHI_CHEN_LIST 顺序一致：子=0 … 亥=11 → iztro timeIndex */
export function shiChenLabelToTimeIndex(label: string): number {
  const idx = SHI_CHEN_OPTIONS.indexOf(label as (typeof SHI_CHEN_OPTIONS)[number]);
  if (idx < 0) return 5;
  return idx;
}

export interface IzroFormInput {
  input_mode: "按阳历" | "按阴历";
  gender: "男" | "女";
  solar_date: string;
  solar_time: string;
  lunar_year: number;
  lunar_month: number;
  lunar_day: number;
  leap_month: boolean;
  shi_chen_label: string;
}

/**
 * 与首页表单一致：阳历用 bySolar；阴历用 byLunar（避免前端重复 lunar→solar）。
 * 返回可 JSON 序列化的纯对象。
 */
export function buildAstrolabeForCreateReport(form: IzroFormInput): Record<string, unknown> {
  const g = form.gender;
  if (form.input_mode === "按阳历") {
    const [y, m, d] = form.solar_date.split("-").map((x) => Number(x));
    const [hh, mm] = form.solar_time.split(":").map((x) => Number(x));
    const ti = solarMinutesToTimeIndex(hh, Number.isFinite(mm) ? mm : 0);
    const raw = astro.bySolar(`${y}-${m}-${d}`, ti, g);
    return JSON.parse(JSON.stringify(raw)) as Record<string, unknown>;
  }
  const ti = shiChenLabelToTimeIndex(form.shi_chen_label);
  const raw = astro.byLunar(
    `${form.lunar_year}-${form.lunar_month}-${form.lunar_day}`,
    ti,
    g,
    !!form.leap_month,
  );
  return JSON.parse(JSON.stringify(raw)) as Record<string, unknown>;
}
