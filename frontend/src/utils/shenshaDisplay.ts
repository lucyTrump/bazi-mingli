/**
 * 将 report「神煞」按柱索引 0–3 归入天干槽 / 地支槽（与 Python report 侧 pillar 神煞归类规则一致）。
 */

export type ShenShaPayload = Record<string, unknown>;

/** 每柱：天干大字格上、地支大字格下的神煞标签（「吉·天德贵人」等） */
export type PillarShenShaBuckets = {
  stemTags: string[][];
  branchTags: string[][];
};

function emptyBuckets(): PillarShenShaBuckets {
  return {
    stemTags: [[], [], [], []],
    branchTags: [[], [], [], []],
  };
}

function appendUniqueStem(buckets: PillarShenShaBuckets, i: number, tag: string): void {
  const row = buckets.stemTags[i];
  if (!row.includes(tag)) row.push(tag);
}

function appendUniqueBranch(buckets: PillarShenShaBuckets, i: number, tag: string): void {
  const row = buckets.branchTags[i];
  if (!row.includes(tag)) row.push(tag);
}

function parseJiShenListItem(item: unknown): { gz: string; wei: "干" | "支" | null } | null {
  if (typeof item === "string" && item.length >= 2) return { gz: item, wei: null };
  if (item && typeof item === "object" && !Array.isArray(item)) {
    const o = item as Record<string, unknown>;
    const gz = o["柱"];
    if (typeof gz === "string" && gz.length >= 2) {
      const w = o["位"];
      if (w === "干" || w === "支") return { gz, wei: w };
      return { gz, wei: null };
    }
  }
  return null;
}

/**
 * @param shensha report["神煞"]
 * @param pillars 年、月、日、时 四柱干支字符串（须与柱序一致）
 */
export function collectPillarShenSha(
  shensha: ShenShaPayload | undefined | null,
  pillars: string[],
): PillarShenShaBuckets {
  const out = emptyBuckets();
  if (!shensha || pillars.length < 4) return out;

  const gzToI = new Map<string, number>();
  pillars.forEach((p, i) => {
    if (typeof p === "string" && p.length >= 2) gzToI.set(p, i);
  });

  const ji = shensha["吉神"];
  if (ji && typeof ji === "object" && !Array.isArray(ji)) {
    for (const [name, v] of Object.entries(ji as Record<string, unknown>)) {
      if (!Array.isArray(v)) continue;
      for (const item of v) {
        const parsed = parseJiShenListItem(item);
        if (!parsed) continue;
        const idx = gzToI.get(parsed.gz);
        if (idx === undefined) continue;
        const tag = `吉·${name}`;
        if (parsed.wei === "干") appendUniqueStem(out, idx, tag);
        else appendUniqueBranch(out, idx, tag);
      }
    }
  }

  const xiong = shensha["凶煞"];
  if (xiong && typeof xiong === "object" && !Array.isArray(xiong)) {
    for (const [name, v] of Object.entries(xiong as Record<string, unknown>)) {
      if (name === "孤辰寡宿" && v && typeof v === "object" && !Array.isArray(v)) {
        const d = v as Record<string, unknown>;
        const gc = typeof d["孤辰"] === "string" ? d["孤辰"] : "";
        const gs = typeof d["寡宿"] === "string" ? d["寡宿"] : "";
        pillars.forEach((p, i) => {
          if (typeof p !== "string" || p.length < 2) return;
          if (gc && p[1] === gc) appendUniqueBranch(out, i, "凶·孤辰");
          if (gs && p[1] === gs) appendUniqueBranch(out, i, "凶·寡宿");
        });
      } else if (Array.isArray(v)) {
        for (const item of v) {
          const parsed = parseJiShenListItem(item);
          if (!parsed) continue;
          const idx = gzToI.get(parsed.gz);
          if (idx === undefined) continue;
          const tag = `凶·${name}`;
          if (parsed.wei === "干") appendUniqueStem(out, idx, tag);
          else appendUniqueBranch(out, idx, tag);
        }
      }
    }
  }

  const kw = shensha["空亡"];
  if (kw && typeof kw === "object" && !Array.isArray(kw)) {
    const kobj = kw as Record<string, unknown>;
    const rawKong = kobj["空亡地支"];
    const kongZhi: string[] = Array.isArray(rawKong)
      ? rawKong.filter((x): x is string => typeof x === "string")
      : [];
    const feng = kobj["命局逢空"];
    const fengList: unknown[] = Array.isArray(feng) ? feng : [];

    pillars.forEach((p, i) => {
      if (typeof p !== "string" || p.length < 2) return;
      const inFeng = fengList.some((gz) => typeof gz === "string" && gz === p);
      if (inFeng) appendUniqueBranch(out, i, "空亡(逢)");
      else if (kongZhi.includes(p[1])) appendUniqueBranch(out, i, "旬空");
    });
  }

  return out;
}

/**
 * 展示说明：天乙、文昌等以支论，标签在地支格下；天德干取/月德干取标在天干格正上方；天德支取标在地支格下。
 */

/**
 * 吉神名（去掉「吉·」后的主体）→ 更短展示；两字名不再缩（如禄神、文昌、驿马保持原样）。
 * 吉凶由 chip 颜色区分，不写吉/凶字。
 */
const SHEN_SHA_JI_SHORT: Record<string, string> = {
  天乙贵人: "天乙",
  天德贵人: "天德",
  月德贵人: "月德",
};

/** 凶煞名：仅对长于两字的名称做简称 */
const SHEN_SHA_XIONG_SHORT: Record<string, string> = {
  咸池桃花: "桃花",
};

/** 标签展示用短文案（不含吉/凶字样） */
export function shenShaTagShortLabel(tag: string): string {
  if (tag === "旬空") return "旬空";
  if (tag === "空亡(逢)") return "逢空";
  if (tag.startsWith("吉·")) {
    const n = tag.slice(2);
    return SHEN_SHA_JI_SHORT[n] ?? n;
  }
  if (tag.startsWith("凶·")) {
    const n = tag.slice(2);
    return SHEN_SHA_XIONG_SHORT[n] ?? n;
  }
  return tag;
}

/** 悬停提示：去掉吉·凶·前缀的全称，保留空亡等原文 */
export function shenShaTagTitle(tag: string): string {
  if (tag.startsWith("吉·") || tag.startsWith("凶·")) return tag.slice(2);
  return tag;
}

function shenShaChipColorClasses(tag: string): string {
  if (tag.startsWith("吉·")) {
    return "border-china-jade/50 bg-china-jade/15 text-china-ink";
  }
  if (tag.startsWith("凶·")) {
    return "border-china-vermilion/45 bg-china-vermilion/10 text-china-ink";
  }
  if (tag.includes("空亡")) {
    return "border-china-amber/55 bg-china-amber/15 text-china-ink";
  }
  return "border-china-mist bg-china-paper text-china-indigo";
}

/** 神煞标签 chip 的 Tailwind 类（吉/凶/空亡等配色） */
export function shenShaChipClass(tag: string): string {
  const base =
    "inline-block max-w-full rounded-md px-1.5 py-0.5 text-xs font-medium leading-snug shadow-guo-sm";
  return `${base} border ${shenShaChipColorClasses(tag)}`;
}

/** 天干/地支大字格下 22px 槽位：更扁，单行可横向滚动 */
export function shenShaBranchChipClass(tag: string): string {
  const base =
    "inline-block max-w-[min(100%,8rem)] shrink-0 truncate rounded border px-0.5 py-0 text-xs font-medium leading-[14px] shadow-guo-sm";
  return `${base} ${shenShaChipColorClasses(tag)}`;
}
