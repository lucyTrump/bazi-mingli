<script setup lang="ts">
/**
 * 四柱天干、地支及藏干字均用「马善政楷书 / Ma Shan Zheng」（Google Fonts），SIL OFL 1.1，可商用。
 */
import { computed, ref, watch } from "vue";
import type { PillarShiShenBundle, ShenShaReport } from "../types/report";
import {
  changShengForGanZhi,
  formatZhiXingChongHeHaiPoLine,
  getGanWuXing,
  getShiShen,
  getZangGanForZhi,
  getZhiWuXing,
  isGanYang,
  isZhiYang,
  naYinForGanZhi,
  parseRiGan,
  shiShenForBranchBenQi,
  shiShenForPillarStem,
} from "../utils/baziDisplay";
import { collectPillarShenSha } from "../utils/shenshaDisplay";
import PillarBranchCell from "./pillar/PillarBranchCell.vue";
import PillarStemCell from "./pillar/PillarStemCell.vue";
import YinYangWuXingRow from "./pillar/YinYangWuXingRow.vue";

function asSubRecord(v: unknown): Record<string, unknown> | undefined {
  if (v && typeof v === "object" && !Array.isArray(v)) return v as Record<string, unknown>;
  return undefined;
}

function solarAgeYears(solar: Record<string, unknown> | undefined): number | null {
  if (!solar) return null;
  const y = Number(solar["年"]);
  const m = Number(solar["月"]);
  const d = Number(solar["日"]);
  if (!Number.isFinite(y) || !Number.isFinite(m) || !Number.isFinite(d)) return null;
  const birth = new Date(y, m - 1, d);
  if (Number.isNaN(birth.getTime())) return null;
  const now = new Date();
  let age = now.getFullYear() - birth.getFullYear();
  const md = now.getMonth() - birth.getMonth();
  if (md < 0 || (md === 0 && now.getDate() < birth.getDate())) age--;
  return Math.max(0, age);
}

function formatSolarLine(solar: Record<string, unknown> | undefined): string {
  if (!solar) return "—";
  const t = String(solar["文本"] ?? "").trim();
  if (t) return t;
  const y = solar["年"];
  const m = solar["月"];
  const d = solar["日"];
  const h = solar["时"];
  const mi = solar["分"];
  if (y != null && m != null && d != null) {
    const hh = Number(h);
    const mm = Number(mi);
    const hs = Number.isFinite(hh) ? String(hh).padStart(2, "0") : "00";
    const ms = Number.isFinite(mm) ? String(mm).padStart(2, "0") : "00";
    return `${String(y).padStart(4, "0")}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")} ${hs}:${ms}`;
  }
  return "—";
}

function formatLunarLine(lunar: Record<string, unknown> | null | undefined): string {
  if (!lunar) return "—";
  const t = String(lunar["文本"] ?? "").trim();
  if (t) return t;
  const y = lunar["年"];
  const m = lunar["月"];
  const d = lunar["日"];
  const sc = lunar["时辰"];
  const head = [y, m, d].filter((x) => x != null && String(x).trim() !== "").join("");
  const tail = sc != null && String(sc).trim() !== "" ? String(sc) : "";
  const s = (head + (head && tail ? "" : "") + (tail ? (head ? " " : "") + tail : "")).trim();
  return s || "—";
}

const props = withDefaults(
  defineProps<{
    siZhu: Record<string, string>;
    /** 如「庚金」，用于十神 */
    riZhu?: string;
    /** 与后端 report「神煞」一致 */
    shenSha?: ShenShaReport | null;
    /** 后端 core.输入：阳历/阴历/性别 */
    birthInput?: Record<string, unknown> | null;
    /** core.输入 缺失时用报告 input.gender */
    genderFallback?: string;
    mingGong?: string;
    mingGongNote?: string;
    daYunList?: Array<Record<string, unknown>>;
    daYunYearlyMap?: Record<string, Array<Record<string, unknown>>> | null;
    /** 服务端 core.四柱十神；缺省时用前端算法兜底 */
    shiShenBundle?: Record<string, PillarShiShenBundle> | null;
    /** 与 core.四柱纳音 一致；缺省时由四柱干支前端推算 */
    siZhuNaYin?: Record<string, string> | null;
    /** 格局、旺衰、用神、刑冲合害（与 core 一致；旧报告可无） */
    chartGeJu?: string;
    chartWangShuai?: string;
    chartWangShuaiScore?: string | number | null;
    chartYongShen?: string;
    /** 与 core.地支刑冲合害破 一致；缺省时仅按地支在前端推算 */
    chartDiZhiXingChongHeHaiPo?: string;
    /** 为 true 时嵌入「排盘结果」子 Tab：去掉外层「排盘结果」标题与独立卡片框，避免双层边框 */
    embeddedInPaipan?: boolean;
  }>(),
  {
    birthInput: null,
    genderFallback: "男",
    mingGong: "",
    mingGongNote: "",
    daYunList: () => [],
    daYunYearlyMap: null,
    shiShenBundle: null,
    siZhuNaYin: null,
    chartGeJu: "",
    chartWangShuai: "",
    chartWangShuaiScore: null,
    chartYongShen: "",
    chartDiZhiXingChongHeHaiPo: "",
    embeddedInPaipan: false,
  },
);

const KEYS = ["年柱", "月柱", "日柱", "时柱"] as const;

const headerTitle = computed(() => {
  const inp = props.birthInput;
  const gender = String(inp?.["性别"] ?? props.genderFallback ?? "—").trim() || "—";
  const solar = asSubRecord(inp?.["阳历出生"]);
  const lunarRaw = inp?.["阴历出生"];
  const lunar =
    lunarRaw && typeof lunarRaw === "object" && !Array.isArray(lunarRaw)
      ? (lunarRaw as Record<string, unknown>)
      : undefined;
  const age = solarAgeYears(solar);
  const ageStr = age != null ? `${age}周岁` : "—";
  return `来者·${gender} ${ageStr}·${formatLunarLine(lunar)} (${formatSolarLine(solar)})`;
});

const mingGongGanZhi = computed(() => {
  const gz = (props.mingGong || "").trim();
  if (gz) return `${gz}`;
  return "";
});

const mingGongLineTitle = computed(() => {
  const note = (props.mingGongNote || "").trim();
  if (note) return `${note}`;
  return note || "";
});

const daYunEight = computed(() => {
  const raw = props.daYunList;
  if (!Array.isArray(raw)) return [];
  return raw
    .slice(0, 8)
    .filter((x): x is Record<string, unknown> => x != null && typeof x === "object" && !Array.isArray(x));
});

const selectedDaYunIndex = ref(0);

watch(
  daYunEight,
  (list) => {
    if (!list.length) {
      selectedDaYunIndex.value = 0;
      return;
    }
    if (selectedDaYunIndex.value < 0 || selectedDaYunIndex.value >= list.length) {
      selectedDaYunIndex.value = 0;
    }
  },
  { immediate: true },
);

const selectedDaYun = computed(() => daYunEight.value[selectedDaYunIndex.value] || null);

const selectedDaYunYearly = computed(() => {
  const dy = selectedDaYun.value;
  const gz = dy ? String(dy["干支"] ?? "").trim() : "";
  if (!gz) return [];
  const rows = props.daYunYearlyMap?.[gz];
  return Array.isArray(rows) ? rows : [];
});

function rowText(v: unknown): string {
  if (v == null) return "";
  return String(v);
}

const riGan = computed(() => parseRiGan(props.riZhu || ""));

const pillarGzList = computed(() => KEYS.map((k) => (props.siZhu?.[k] || "").trim()));

const pillarShenShaBuckets = computed(() =>
  collectPillarShenSha(props.shenSha ?? undefined, pillarGzList.value),
);

const patternSystemSummary = computed(() => {
  const ge = (props.chartGeJu || "").trim();
  const ws = (props.chartWangShuai || "").trim();
  const ys = (props.chartYongShen || "").trim();
  const sc = props.chartWangShuaiScore;
  const parts: string[] = [];
  if (ge) parts.push(`格局：${ge}`);
  if (ws) {
    const tail =
      sc != null && String(sc).trim() !== "" ? `（得分 ${String(sc).trim()}）` : "";
    parts.push(`旺衰：${ws}${tail}`);
  }
  if (ys) parts.push(`用神：${ys}`);
  return parts.length ? parts.join("　") : "";
});

const diZhiXingChongHeHaiPoLine = computed(() => {
  const fromServer = (props.chartDiZhiXingChongHeHaiPo || "").trim();
  if (fromServer) return fromServer;
  return formatZhiXingChongHeHaiPoLine(pillarGzList.value);
});

const pillars = computed(() =>
  KEYS.map((k, idx) => {
    const gz = pillarGzList.value[idx] || "";
    const stem = gz[0] || "";
    const branch = gz[1] || "";
    const rg = riGan.value;
    const stemChangSheng =
      idx === 2 ? "" : stem && branch ? changShengForGanZhi(stem, branch) : "";
    const branchChangSheng = rg && branch ? changShengForGanZhi(rg, branch) : "";
    const srv = props.shiShenBundle?.[k];
    const stemLabel =
      srv && typeof srv["天干十神"] === "string" && srv["天干十神"] !== ""
        ? srv["天干十神"]
        : shiShenForPillarStem(rg, stem, idx);
    const branchShiShenLabel =
      srv && typeof srv["地支十神"] === "string" && srv["地支十神"] !== ""
        ? srv["地支十神"]
        : branch
          ? shiShenForBranchBenQi(rg, branch)
          : "";
    const zangRows =
      srv?.藏干 && Array.isArray(srv.藏干) && srv.藏干.length > 0
        ? srv.藏干
            .map((x) => ({
              gan: String(x?.干 ?? "").trim(),
              shiShen: String(x?.十神 ?? "").trim(),
            }))
            .filter((r) => r.gan)
        : getZangGanForZhi(branch).map((zg) => ({
            gan: zg,
            shiShen: getShiShen(rg, zg) || "",
          }));
    const naFromServer = props.siZhuNaYin?.[k]?.trim();
    const naYin =
      naFromServer && naFromServer.length > 0 ? naFromServer : naYinForGanZhi(gz);
    return {
      idx,
      stem,
      branch,
      stemLabel,
      branchShiShenLabel,
      zangRows,
      stemChangSheng,
      branchChangSheng,
      stemShenShaTags: pillarShenShaBuckets.value.stemTags[idx] || [],
      branchShenShaTags: pillarShenShaBuckets.value.branchTags[idx] || [],
      stemWx: getGanWuXing(stem),
      stemYang: isGanYang(stem),
      branchWx: getZhiWuXing(branch),
      branchYang: isZhiYang(branch),
      naYin,
    };
  }),
);
</script>

<template>
  <section :class="embeddedInPaipan ? 'space-y-3' : 'pillar-card'">
    <h3 class="mb-3 text-base leading-snug sm:text-lg">
      <template v-if="!embeddedInPaipan">
        <span class="guo-title text-china-indigo">排盘结果：</span>
      </template>
      <span class="font-traditional text-md font-bold">{{ headerTitle }}</span>
    </h3>
    <div
      class="mx-auto grid w-full min-w-0 grid-cols-4 items-start gap-x-1 md:gap-x-4"
    >
      <div
        v-for="p in pillars"
        :key="p.idx"
        class="flex min-w-0 flex-col items-stretch gap-0.5 md:gap-1 px-0"
      >
        <PillarStemCell
          :stem="p.stem"
          :stem-label="p.stemLabel"
          :stem-chang-sheng="p.stemChangSheng"
          :stem-wx="p.stemWx"
          :stem-yang="p.stemYang"
          :stem-shen-sha-tags="p.stemShenShaTags"
        />
        <PillarBranchCell
          :branch="p.branch"
          :branch-shi-shen-label="p.branchShiShenLabel"
          :branch-chang-sheng="p.branchChangSheng"
          :branch-wx="p.branchWx"
          :branch-yang="p.branchYang"
          :branch-shen-sha-tags="p.branchShenShaTags"
        />
        <div
          class="mt-1 flex min-h-8 w-full flex-col items-center justify-center gap-px md:flex-row"
        >
          <div
            v-for="row in p.zangRows"
            :key="row.gan"
            class="box-border flex w-full flex-row items-center justify-between rounded-md border border-china-mist/80 bg-china-paper/85 px-px py-0.5 text-center shadow-guo-sm md:w-1/3 md:flex-col md:justify-center md:gap-px md:p-2"
          >
            <span
              class="max-w-full truncate text-xs font-bold leading-none text-china-indigo md:text-sm"
            >{{ row.shiShen }}</span>
            <span
              class="font-brush text-base font-normal leading-none tracking-tight text-china-ink md:text-2xl"
            >{{ row.gan }}</span>
            <YinYangWuXingRow
              v-if="row.gan && (getGanWuXing(row.gan) || isGanYang(row.gan) !== null)"
              variant="zang"
              :yang="isGanYang(row.gan)"
              :wuxing="getGanWuXing(row.gan)"
            />
          </div>
        </div>
        <div
          class="mt-1.5 w-full rounded-md border border-china-mist/70 bg-china-paper/70 px-1 py-1 text-center shadow-guo-sm"
        >
          <div class="text-[10px] font-semibold leading-none text-china-indigo/85">纳音</div>
          <div
            class="mt-0.5 truncate font-traditional text-xs font-medium leading-tight text-china-ink md:text-sm"
            :title="p.naYin || undefined"
          >
            {{ p.naYin || "—" }}
          </div>
        </div>
      </div>
    </div>

    <div class="mt-4 pt-3">
      <h4 class="mb-1.5 text-md font-bold text-china-indigo">命宫</h4>
      <p class="leading-relaxed">
        <span v-if="mingGongLineTitle" class="font-brush text-china-ink text-xl md:text-2xl font-bold">
        {{ mingGongGanZhi }}
        </span>
        <span v-if="mingGongLineTitle" class="text-xs md:text-sm">
          ({{ mingGongLineTitle }})
        </span>
        <template v-else>—</template>
      </p>
    </div>

    <div class="mt-4 pt-3">
      <h4 class="mb-1.5 text-md font-bold text-china-indigo">格局系统</h4>
      <p
        class="rounded-md border border-china-mist/75 bg-china-paper/80 px-2 py-2 text-sm leading-relaxed text-china-ink shadow-guo-sm"
      >
        <span v-if="patternSystemSummary">{{ patternSystemSummary }}</span>
        <span v-else class="text-china-indigo/70">—</span>
      </p>
    </div>

    <div class="mt-4 pt-3">
      <h4 class="mb-1.5 text-md font-bold text-china-indigo">刑冲合害</h4>
      <p class="mb-1.5 text-[11px] leading-snug text-china-indigo/75 md:text-xs">
        地支：刑、冲、六合、害、破（含自刑、三刑）
      </p>
      <p
        class="rounded-md border border-china-mist/70 bg-china-paper/75 px-2 py-2 text-xs leading-relaxed text-china-ink shadow-guo-sm md:text-sm"
        :title="diZhiXingChongHeHaiPoLine"
      >
        {{ diZhiXingChongHeHaiPoLine }}
      </p>
    </div>

    <div class="mt-4 pt-3">
      <h4 class="mb-2 text-md font-bold text-china-indigo">大运（八步）</h4>
      <div v-if="daYunEight.length" class="grid grid-cols-4 gap-2 md:flex">
        <button
          v-for="(d, i) in daYunEight"
          :key="i"
          type="button"
          class="rounded-lg border px-2 py-2 text-center shadow-guo-sm transition-all"
          :class="
            i === selectedDaYunIndex
              ? 'border-china-vermilion bg-china-vermilion/10'
              : 'border-china-mist/80 bg-china-paper/85 hover:bg-china-mist/20'
          "
          @click="selectedDaYunIndex = i"
        >
          <div class="text-sm font-medium text-china-indigo/90">
            第{{ i + 1 }}运
          </div>
          <div class="font-brush text-xl md:text-2xl leading-tight text-china-ink">
            {{ String(d['干支'] ?? '—') }}
          </div>
          <div class="mt-0.5 text-sm text-china-indigo/85">
            {{ String(d['起岁'] ?? '') }}–{{ String(d['止岁'] ?? '') }}岁
            <span v-if="d['十神']" class="block truncate">{{ String(d['十神']) }}</span>
          </div>
        </button>
      </div>

      <div v-if="selectedDaYun" class="mt-3 rounded-lg border border-china-mist/80 bg-china-paper/80 p-2.5">
        <h5 class="mb-2 text-sm font-bold text-china-indigo">
          {{ String(selectedDaYun['干支'] ?? '—') }}（{{ String(selectedDaYun['起岁'] ?? '') }}-{{ String(selectedDaYun['止岁'] ?? '') }}岁）逐年流年分析
        </h5>
        <div v-if="!selectedDaYunYearly.length" class="text-sm text-china-indigo/80">
          暂无该步大运的逐年分析数据
        </div>
        <div v-else class="grid gap-2">
          <details
            v-for="(it, idx) in selectedDaYunYearly"
            :key="idx"
            class="rounded-md border border-china-mist/70 bg-china-paper/90 p-2"
          >
            <summary class="cursor-pointer list-none text-sm text-china-ink">
              <span class="font-semibold">{{ rowText(it['公历年']) }}年</span>
              <span class="ml-2">虚岁{{ rowText(it['虚岁']) }}</span>
              <span class="ml-2">流年 {{ rowText(it['流年']) }}</span>
              <span class="ml-2 rounded-sm bg-china-mist/60 px-1.5 py-0.5 text-xs text-china-indigo">
                {{ rowText(it['吉凶标签']) }}
              </span>
              <span class="ml-2 text-china-indigo/90">{{ rowText(it['逐年简述']) }}</span>
            </summary>
            <p class="mt-2 whitespace-pre-line text-sm leading-relaxed text-china-indigo">
              {{ rowText(it['综合分析']) }}
            </p>
          </details>
        </div>
      </div>
      <p v-else class="text-sm text-china-indigo/80">—</p>
    </div>
  </section>
</template>
