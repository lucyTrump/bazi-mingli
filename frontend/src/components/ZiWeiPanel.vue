<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{
  ziwei: Record<string, unknown> | null | undefined;
  ziweiPromptText?: string | null;
}>();

/** 外圈十二地支方位（与纸盘常见排法一致），参见 https://docs.iztro.com/learn/astrolabe.html */
const BRANCH_SLOTS: { branch: string; gridArea: string }[] = [
  { branch: "巳", gridArea: "1 / 1 / 2 / 2" },
  { branch: "午", gridArea: "1 / 2 / 2 / 3" },
  { branch: "未", gridArea: "1 / 3 / 2 / 4" },
  { branch: "申", gridArea: "1 / 4 / 2 / 5" },
  { branch: "辰", gridArea: "2 / 1 / 3 / 2" },
  { branch: "酉", gridArea: "2 / 4 / 3 / 5" },
  { branch: "卯", gridArea: "3 / 1 / 4 / 2" },
  { branch: "戌", gridArea: "3 / 4 / 4 / 5" },
  { branch: "寅", gridArea: "4 / 1 / 5 / 2" },
  { branch: "丑", gridArea: "4 / 2 / 5 / 3" },
  { branch: "子", gridArea: "4 / 3 / 5 / 4" },
  { branch: "亥", gridArea: "4 / 4 / 5 / 5" },
];

const palacesByBranch = computed(() => {
  const raw = props.ziwei?.palaces;
  const m = new Map<string, Record<string, unknown>>();
  if (!Array.isArray(raw)) return m;
  for (const p of raw) {
    if (!p || typeof p !== "object") continue;
    const br = String((p as { earthlyBranch?: unknown }).earthlyBranch || "").trim();
    if (br) m.set(br, p as Record<string, unknown>);
  }
  return m;
});

function stemBranch(p: Record<string, unknown> | undefined): string {
  if (!p) return "—";
  const a = String(p.heavenlyStem ?? "").trim();
  const b = String(p.earthlyBranch ?? "").trim();
  const s = `${a}${b}`;
  return s || "—";
}

interface StarEntry {
  name: string;
  brightness: string;
  mutagen: string;
  type: string;
  scope: string;
}

function starEntries(
  p: Record<string, unknown> | undefined,
  kind: "majorStars" | "minorStars" | "adjectiveStars",
  withBrightness: boolean,
): StarEntry[] {
  if (!p) return [];
  const arr = p[kind];
  if (!Array.isArray(arr)) return [];
  const seen = new Set<string>();
  const out: StarEntry[] = [];
  for (const it of arr) {
    if (!it || typeof it !== "object") continue;
    const o = it as { name?: unknown; brightness?: unknown; mutagen?: unknown; type?: unknown; scope?: unknown };
    const name = String(o.name ?? "").trim();
    if (!name || seen.has(name)) continue;
    seen.add(name);
    out.push({
      name,
      brightness: withBrightness ? String(o.brightness ?? "").trim() : "",
      mutagen: String(o.mutagen ?? "").trim(),
      type: String(o.type ?? "").trim(),
      scope: String(o.scope ?? "").trim(),
    });
  }
  return out;
}

/** 文档：禄红、权蓝、科绿、忌黑 */
function mutagenChipClass(m: string): string {
  switch (m) {
    case "禄":
      return "bg-red-100 text-red-900 ring-1 ring-red-300/80";
    case "权":
      return "bg-sky-100 text-sky-950 ring-1 ring-sky-400/70";
    case "科":
      return "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-400/70";
    case "忌":
      return "bg-neutral-800 text-neutral-50 ring-1 ring-neutral-600";
    default:
      return "";
  }
}

function decadalBlock(p: Record<string, unknown> | undefined): string {
  if (!p) return "";
  const st = p.decadal;
  if (!st || typeof st !== "object") return "";
  const o = st as { range?: unknown; heavenlyStem?: unknown; earthlyBranch?: unknown };
  const r = o.range;
  const stem = String(o.heavenlyStem ?? "").trim();
  const br = String(o.earthlyBranch ?? "").trim();
  const ganzhi = stem && br ? `${stem}${br}` : "";
  if (Array.isArray(r) && r.length >= 2) {
    return ganzhi ? `大限 ${ganzhi}　${r[0]}–${r[1]}岁` : `大限　${r[0]}–${r[1]}岁`;
  }
  return ganzhi ? `大限 ${ganzhi}` : "";
}

function agesFull(p: Record<string, unknown> | undefined): string {
  if (!p) return "";
  const ages = p.ages;
  if (!Array.isArray(ages) || !ages.length) return "";
  return ages.map((x) => String(x)).join(" ");
}

function typeShort(t: string): string {
  const map: Record<string, string> = {
    major: "主",
    soft: "辅",
    tough: "煞",
    adjective: "杂",
    flower: "花",
    lucun: "禄",
    tianma: "马",
    helper: "解",
  };
  return map[t] || t.slice(0, 1);
}

const rawDateLines = computed(() => {
  const z = props.ziwei;
  if (!z || typeof z !== "object") return [] as string[];
  const rd = z.rawDates;
  if (!rd || typeof rd !== "object") return [];
  const lines: string[] = [];
  const ld = (rd as { lunarDate?: Record<string, unknown> }).lunarDate;
  if (ld && typeof ld === "object") {
    const y = ld.lunarYear,
      m = ld.lunarMonth,
      d = ld.lunarDay,
      leap = ld.isLeap;
    if (y != null && m != null && d != null) {
      lines.push(`农历　${y}年${m}月${d}日${leap ? "（闰月）" : ""}`);
    }
  }
  const cd = (rd as { chineseDate?: Record<string, unknown> }).chineseDate;
  if (cd && typeof cd === "object") {
    const fmt = (pair: unknown) =>
      Array.isArray(pair) && pair.length >= 2 ? `${String(pair[0])}${String(pair[1])}` : "";
    const y = fmt(cd.yearly),
      mo = fmt(cd.monthly),
      da = fmt(cd.daily),
      ho = fmt(cd.hourly);
    if (y || mo || da || ho) {
      lines.push(`四柱干支　年柱${y || "—"}　月柱${mo || "—"}　日柱${da || "—"}　时柱${ho || "—"}`);
    }
  }
  return lines;
});

const soulPalaceName = computed(() => {
  const br = String(props.ziwei?.earthlyBranchOfSoulPalace ?? "").trim();
  if (!br) return "";
  const p = palacesByBranch.value.get(br);
  return p ? String(p.name ?? "") : "";
});

const bodyPalaceName = computed(() => {
  const br = String(props.ziwei?.earthlyBranchOfBodyPalace ?? "").trim();
  if (!br) return "";
  const p = palacesByBranch.value.get(br);
  return p ? String(p.name ?? "") : "";
});
</script>

<template>
  <div class="space-y-4 text-sm text-china-ink">
    <template v-if="ziwei && Array.isArray(ziwei.palaces) && ziwei.palaces.length">
      <p class="text-xs text-china-indigo/85">
        以下为「十二人事宫 + 中宫」本命盘静态数据，运限叠盘时的「流耀」需调用 <code class="rounded bg-china-mist/50 px-0.5">horoscope</code>
      </p>

      <!-- 四化图例 -->
      <div
        class="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-lg border border-china-mist/70 bg-china-paper/90 px-2.5 py-1.5 text-[10px] text-china-indigo sm:text-xs"
      >
        <span class="font-bold text-china-vermilion">生年四化</span>
        <span class="inline-flex items-center gap-0.5"
          ><span class="rounded px-1 py-px text-[10px] font-bold" :class="mutagenChipClass('禄')">禄</span>化禄</span
        >
        <span class="inline-flex items-center gap-0.5"
          ><span class="rounded px-1 py-px text-[10px] font-bold" :class="mutagenChipClass('权')">权</span>化权</span
        >
        <span class="inline-flex items-center gap-0.5"
          ><span class="rounded px-1 py-px text-[10px] font-bold" :class="mutagenChipClass('科')">科</span>化科</span
        >
        <span class="inline-flex items-center gap-0.5"
          ><span class="rounded px-1 py-px text-[10px] font-bold" :class="mutagenChipClass('忌')">忌</span>化忌</span
        >
      </div>

      <div class="w-full overflow-x-auto pb-1">
        <div
          class="mx-auto w-[min(100%,52rem)] min-w-[32rem] rounded-xl border-2 border-china-vermilion/35 bg-china-vermilion/20 p-px shadow-guo sm:min-w-[36rem] lg:min-w-[42rem]"
          style="
            font-family: 'Noto Serif SC', 'Songti SC', ui-serif, Georgia, serif;
            display: grid;
            grid-template-columns: repeat(4, minmax(8.75rem, 1fr));
            grid-template-rows: repeat(4, minmax(11.5rem, auto));
            min-height: 42rem;
          "
        >
          <div
            v-for="slot in BRANCH_SLOTS"
            :key="slot.branch"
            class="relative flex min-h-0 min-w-0 flex-col border border-china-mist/80 bg-china-paper/95 p-1.5 text-[10px] leading-snug text-china-ink shadow-inner sm:p-2 sm:text-[11px] lg:min-h-[12.5rem] lg:p-2.5 lg:text-xs"
            :style="{ gridArea: slot.gridArea }"
          >
            <template v-if="palacesByBranch.get(slot.branch)">
              <div class="mb-1 flex flex-wrap items-center justify-between gap-0.5 border-b border-china-mist/60 pb-1">
                <div class="flex flex-wrap items-center gap-1">
                  <span class="text-sm font-bold text-china-vermilion lg:text-base">{{
                    String(palacesByBranch.get(slot.branch)?.name ?? "")
                  }}</span>
                  <span
                    v-if="palacesByBranch.get(slot.branch)?.isBodyPalace"
                    class="rounded border border-china-vermilion/50 px-1 py-px text-[9px] font-bold text-china-vermilion"
                    >身宫</span
                  >
                  <span
                    v-if="palacesByBranch.get(slot.branch)?.isOriginalPalace"
                    class="rounded border border-china-jade/45 bg-china-jade/10 px-1 py-px text-[9px] font-bold text-china-jade"
                    >来因</span
                  >
                </div>
                <span class="text-[10px] text-china-indigo/70" v-if="palacesByBranch.get(slot.branch)?.index != null"
                  >序{{ String(palacesByBranch.get(slot.branch)?.index) }}</span
                >
              </div>
              <div class="mb-1 text-[11px] font-semibold tracking-wide text-china-indigo sm:text-xs lg:text-sm">
                宫干支 {{ stemBranch(palacesByBranch.get(slot.branch)) }}
              </div>

              <div class="min-h-0 flex-1 space-y-1 overflow-y-auto pr-0.5">
                <!-- 主星 -->
                <div v-if="starEntries(palacesByBranch.get(slot.branch), 'majorStars', true).length">
                  <p class="mb-0.5 text-[9px] font-bold uppercase tracking-wide text-china-vermilion/90">主星</p>
                  <div class="flex flex-wrap gap-1">
                    <span
                      v-for="(s, idx) in starEntries(palacesByBranch.get(slot.branch), 'majorStars', true)"
                      :key="'m' + idx + s.name"
                      class="inline-flex max-w-full flex-wrap items-baseline gap-x-1 gap-y-0.5 rounded border border-china-mist/90 bg-white/70 px-1 py-0.5"
                    >
                      <span class="font-semibold text-china-ink">{{ s.name }}</span>
                      <span
                        v-if="s.brightness"
                        class="rounded border border-china-mist/80 bg-china-paper/90 px-0.5 font-semibold tabular-nums text-china-ink text-inherit"
                        >{{ s.brightness }}</span
                      >
                      <span
                        v-if="s.mutagen"
                        class="rounded px-0.5 text-[9px] font-bold leading-none"
                        :class="mutagenChipClass(s.mutagen)"
                        >{{ s.mutagen }}</span
                      >
                      <span class="text-[8px] text-china-indigo/55">{{ typeShort(s.type) }}</span>
                    </span>
                  </div>
                </div>
                <!-- 辅星 -->
                <div v-if="starEntries(palacesByBranch.get(slot.branch), 'minorStars', true).length">
                  <p class="mb-0.5 text-[9px] font-bold text-china-indigo">辅星（六吉六煞等）</p>
                  <div class="flex flex-wrap gap-1">
                    <span
                      v-for="(s, idx) in starEntries(palacesByBranch.get(slot.branch), 'minorStars', true)"
                      :key="'n' + idx + s.name"
                      class="inline-flex max-w-full flex-wrap items-baseline gap-x-1 gap-y-0.5 rounded border border-china-mist/70 bg-china-mist/10 px-1 py-0.5"
                    >
                      <span class="font-medium text-china-ink">{{ s.name }}</span>
                      <span
                        v-if="s.brightness"
                        class="rounded border border-china-mist/80 bg-white/80 px-0.5 font-semibold tabular-nums text-china-ink text-inherit"
                        >{{ s.brightness }}</span
                      >
                      <span v-if="s.mutagen" class="rounded px-0.5 text-[8px] font-bold" :class="mutagenChipClass(s.mutagen)">{{
                        s.mutagen
                      }}</span>
                    </span>
                  </div>
                </div>
                <!-- 杂耀 -->
                <div v-if="starEntries(palacesByBranch.get(slot.branch), 'adjectiveStars', false).length">
                  <p class="mb-0.5 text-[9px] font-bold text-china-indigo/85">杂耀</p>
                  <p class="break-words text-[9px] leading-relaxed text-china-indigo/90 lg:text-[10px]">
                    {{
                      starEntries(palacesByBranch.get(slot.branch), "adjectiveStars", false)
                        .map((s) => s.name)
                        .join("　")
                    }}
                  </p>
                </div>

                <!-- 神煞（分类与文档一致） -->
                <div
                  class="space-y-0.5 border-t border-dotted border-china-mist/60 pt-1 text-[9px] text-china-indigo/80 lg:text-[10px]"
                >
                  <p>
                    <span class="font-semibold text-china-ink/80">长生十二神</span>　{{
                      String(palacesByBranch.get(slot.branch)?.changsheng12 ?? "—")
                    }}
                  </p>
                  <p>
                    <span class="font-semibold text-china-ink/80">博士十二神</span>　{{
                      String(palacesByBranch.get(slot.branch)?.boshi12 ?? "—")
                    }}
                  </p>
                  <p>
                    <span class="font-semibold text-china-ink/80">流年将前十二神</span>　{{
                      String(palacesByBranch.get(slot.branch)?.jiangqian12 ?? "—")
                    }}
                  </p>
                  <p>
                    <span class="font-semibold text-china-ink/80">流年岁前十二神</span>　{{
                      String(palacesByBranch.get(slot.branch)?.suiqian12 ?? "—")
                    }}
                  </p>
                </div>

                <p class="text-[9px] font-semibold text-china-indigo lg:text-[10px]">
                  {{ decadalBlock(palacesByBranch.get(slot.branch)) }}
                </p>
                <p class="break-words text-[9px] leading-relaxed text-china-indigo/75 lg:text-[10px]">
                  <span class="font-semibold text-china-ink/80">小限（虚岁）</span>　{{ agesFull(palacesByBranch.get(slot.branch)) || "—" }}
                </p>
              </div>
            </template>
            <div v-else class="flex h-full min-h-[8rem] items-center justify-center text-china-indigo/45">{{ slot.branch }}支</div>
          </div>

          <!-- 中宫 -->
          <div
            class="relative flex min-h-0 flex-col justify-between gap-1 overflow-y-auto border border-china-vermilion/35 bg-gradient-to-b from-china-paper via-china-mist/12 to-china-paper p-2 text-left text-[10px] leading-snug sm:gap-1.5 sm:p-2.5 sm:text-[11px] lg:p-3 lg:text-xs"
            style="grid-area: 2 / 2 / 4 / 4"
          >
            <div
              class="pointer-events-none absolute inset-2 rounded-md border border-dashed border-china-vermilion/25"
              aria-hidden="true"
            />
            <div
              class="pointer-events-none absolute left-1/2 top-1/2 h-[125%] w-px -translate-x-1/2 -translate-y-1/2 rotate-45 bg-china-vermilion/12"
              aria-hidden="true"
            />
            <div
              class="pointer-events-none absolute left-1/2 top-1/2 h-[125%] w-px -translate-x-1/2 -translate-y-1/2 -rotate-45 bg-china-vermilion/12"
              aria-hidden="true"
            />

            <div class="relative text-center">
              <p class="text-sm font-bold tracking-[0.2em] text-china-vermilion lg:text-base">命盘 · 中宫</p>
              <p class="mt-0.5 text-[10px] text-china-indigo/90">三方四正：以命宫为核心，参迁移、财帛、官禄</p>
            </div>

            <div class="relative space-y-0.5 text-[10px] sm:text-[11px]">
              <p v-if="ziwei.lunarDate" class="font-medium">{{ String(ziwei.lunarDate) }}</p>
              <p v-if="ziwei.solarDate"><span class="text-china-indigo/75">阳历</span> {{ String(ziwei.solarDate) }}</p>
              <p v-for="(ln, i) in rawDateLines" :key="'rd' + i" class="text-china-indigo/90">{{ ln }}</p>
              <p v-if="ziwei.chineseDate">
                <span class="text-china-indigo/75">四柱字符串</span> {{ String(ziwei.chineseDate) }}
              </p>
              <p v-if="ziwei.time || ziwei.timeRange">
                <span class="text-china-indigo/75">时辰</span> {{ String(ziwei.time ?? "") }}
                <span v-if="ziwei.timeRange" class="text-china-indigo/65">（{{ String(ziwei.timeRange) }}）</span>
              </p>
              <p v-if="ziwei.sign || ziwei.zodiac">
                <span class="text-china-indigo/75">星座 / 生肖</span> {{ String(ziwei.sign ?? "") }}　{{ String(ziwei.zodiac ?? "") }}
              </p>
            </div>

            <div class="relative grid grid-cols-1 gap-1 border-t border-china-mist/40 pt-1 text-[10px] sm:grid-cols-2 sm:text-[11px]">
              <p v-if="ziwei.soul"><span class="text-china-indigo/75">命主</span> {{ String(ziwei.soul) }}</p>
              <p v-if="ziwei.body"><span class="text-china-indigo/75">身主</span> {{ String(ziwei.body) }}</p>
              <p v-if="ziwei.fiveElementsClass" class="sm:col-span-2">
                <span class="text-china-indigo/75">五行局</span> {{ String(ziwei.fiveElementsClass) }}
              </p>
              <p v-if="ziwei.earthlyBranchOfSoulPalace" class="sm:col-span-2">
                <span class="text-china-indigo/75">命宫</span> 在{{ String(ziwei.earthlyBranchOfSoulPalace) }}支
                <span v-if="soulPalaceName" class="text-china-vermilion">（{{ soulPalaceName }}）</span>
              </p>
              <p v-if="ziwei.earthlyBranchOfBodyPalace" class="sm:col-span-2">
                <span class="text-china-indigo/75">身宫</span> 在{{ String(ziwei.earthlyBranchOfBodyPalace) }}支
                <span v-if="bodyPalaceName" class="text-china-vermilion">（{{ bodyPalaceName }}）</span>
              </p>
            </div>
          </div>
        </div>
      </div>

      <details v-if="ziweiPromptText?.trim()" class="rounded-xl border border-china-mist/80 bg-china-paper/60">
        <summary class="cursor-pointer select-none px-3 py-2 text-xs font-bold text-china-indigo hover:text-china-vermilion">
          查看与命理分析一致的紫微文本摘要
        </summary>
        <pre
          class="max-h-64 overflow-y-auto whitespace-pre-wrap border-t border-china-mist/50 px-3 py-2 font-sans text-[11px] leading-relaxed text-china-ink/90"
          >{{ ziweiPromptText }}</pre
        >
      </details>
    </template>
    <p v-else class="text-china-indigo">本报告未包含紫微斗数数据（可能为旧记录或排盘未完成）。</p>
  </div>
</template>
