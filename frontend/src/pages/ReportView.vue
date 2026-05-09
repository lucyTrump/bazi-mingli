<script setup lang="ts">
import { computed, inject, onBeforeUnmount, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import {
  DialogClose,
  DialogContent,
  DialogOverlay,
  DialogPortal,
  DialogRoot,
  DialogTitle,
  TabsContent,
  TabsList,
  TabsRoot,
  TabsTrigger,
} from "reka-ui";
import LifeKLineChart from "../components/LifeKLineChart.vue";
import LuckYearsPanel from "../components/LuckYearsPanel.vue";
import ReportTextCard from "../components/ReportTextCard.vue";
import SiZhuCard from "../components/SiZhuCard.vue";
import ZiWeiPanel from "../components/ZiWeiPanel.vue";
import { SHI_CHEN_OPTIONS } from "../constants/baziUi";
import { ApiRequestError, getReportById, startReportKline, startReportProAnalysis } from "../services/api";
import type { FullReportResponse, LlmTaskProgress } from "../types/report";
import { reportCreateBootstrapKey } from "../providers/reportCreateBootstrap";
import {
  clearInitialReport,
  normalizeReportId,
  readHistoryInitialReport,
  readInitialReport,
} from "../utils/reportInitial";

const props = defineProps<{
  reportId: string;
}>();

const router = useRouter();
const vueRoute = useRoute();
const reportBootstrap = inject(reportCreateBootstrapKey);

const tabTriggerClass =
  "shrink-0 whitespace-nowrap rounded-t-xl px-2.5 py-1.5 text-xs font-bold transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-china-vermilion focus-visible:ring-offset-2 focus-visible:ring-offset-china-paper data-[state=active]:bg-china-vermilion data-[state=active]:text-white data-[state=active]:shadow-guo-sm data-[state=inactive]:text-china-indigo data-[state=inactive]:hover:bg-china-mist/35 sm:px-4 sm:py-2 sm:text-sm";

/** 「排盘结果」内：四柱 / 紫微 同级切换 */
const paipanTabTriggerClass =
  "shrink-0 whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-bold transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-china-vermilion focus-visible:ring-offset-2 focus-visible:ring-offset-china-paper data-[state=active]:bg-china-vermilion data-[state=active]:text-white data-[state=active]:shadow-guo-sm data-[state=inactive]:text-china-indigo data-[state=inactive]:hover:bg-china-mist/40 sm:px-3 sm:py-2 sm:text-sm";

const fabClass =
  "fixed z-40 rounded-full border-2 border-china-vermilion bg-china-vermilion px-4 py-2.5 text-xs font-bold text-white shadow-guo transition-all duration-300 hover:-translate-y-1 hover:brightness-105 hover:shadow-guo focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-china-vermilion focus-visible:ring-offset-2 focus-visible:ring-offset-china-paper active:scale-95 sm:px-5 sm:py-3 sm:text-sm";

const dialogOverlayClass = "fixed inset-0 z-[200] bg-china-ink/45 backdrop-blur-[2px]";
const dialogContentClass =
  "fixed left-1/2 top-1/2 z-[201] max-h-[min(90vh,40rem)] w-[min(calc(100vw-2rem),26rem)] -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-2xl border border-china-mist bg-china-paper/95 p-4 shadow-guo backdrop-blur-sm";

const report = ref<FullReportResponse | null>(null);
const loadErr = ref("");
const refreshing = ref(false);
const reportSubTab = ref<"luck" | "text" | "kline" | "pro">("text");
const paipanViewTab = ref<"bazi" | "ziwei">("bazi");
const retestDialogOpen = ref(false);
const klineTabErr = ref("");
const proAnalysisTabErr = ref("");

const form = ref({
  input_mode: "按阳历" as "按阳历" | "按阴历",
  gender: "男" as "男" | "女",
  use_lunar: true,
  solar_date: "1990-05-15",
  solar_time: "10:00",
  lunar_year: 1990,
  lunar_month: 4,
  lunar_day: 21,
  leap_month: false,
  shi_chen_label: "巳(09:00-10:59)",
});

/** 路由切换时递增，丢弃过期的异步 GET 结果 */
let reportLoadGeneration = 0;

/** 须在含 immediate 的 watch 之前声明，避免 stopKlinePoll 命中 TDZ */
let klinePollTimer: number | null = null;
/** 当前正在为哪份报告轮询（避免重复 startKlinePoll 风暴） */
let klinePollReportId = "";

/** 人生 K 线 / 专业分析生成慢（DeepSeek）；pending 时缩短轮询以便展示流式进度 */
const KLINE_POLL_INTERVAL_MS = 2500;
const PRO_ANALYSIS_POLL_INTERVAL_MS = 2500;

function llmPhaseLabel(p: LlmTaskProgress | null | undefined): string {
  const ph = String(p?.phase ?? "");
  switch (ph) {
    case "queued":
      return "排队中，即将请求模型…";
    case "streaming":
      return "正在接收模型输出（流式）";
    case "parsing":
      return "首段接收完成，正在解析与校验 JSON";
    case "continuing": {
      const r = p?.round;
      const m = p?.max_rounds;
      if (typeof r === "number" && typeof m === "number") {
        return `JSON 需多轮补全（第 ${r} / ${m} 轮续写）`;
      }
      return "续写补全中…";
    }
    case "repair":
      return "正在修复 JSON 结构（兜底）";
    default:
      return "正在处理…";
  }
}

function llmProgressBarWidth(p: LlmTaskProgress | null | undefined): number {
  const c = Number(p?.chars ?? 0);
  if (c <= 0) return 7;
  const w = 10 + Math.min(78, Math.log10(c + 20) * 28);
  return Math.min(92, w);
}

let proPollTimer: number | null = null;
let proPollReportId = "";

/** 与 create/GET 约定一致：core 有四柱或日主即可展示（不等 status、不另设 loading） */
function coreHasContent(r: FullReportResponse | null): boolean {
  const c = r?.core;
  if (!c || typeof c !== "object") return false;
  const sz = c["四柱"] as Record<string, unknown> | undefined;
  if (sz && typeof sz === "object" && Object.keys(sz).length > 0) return true;
  return String(c["日主"] ?? "").trim().length > 0;
}

const coreReady = computed(() => coreHasContent(report.value));

/** 无有效 core 且无错误时显示全屏「加载中」 */
const showFullLoading = computed(() => !coreReady.value && !loadErr.value);

function currentRouteReportId(): string {
  const raw = props.reportId || String(vueRoute.params.reportId || "");
  return raw ? normalizeReportId(raw) : "";
}

async function loadReport(id: string, opts?: { generation?: number }) {
  const generation = opts?.generation;
  refreshing.value = true;
  loadErr.value = "";
  try {
    const data = await getReportById(id);
    if (generation !== undefined && generation !== reportLoadGeneration) {
      return;
    }
    if (normalizeReportId(id) !== currentRouteReportId()) {
      return;
    }
    report.value = data;
    if (data.status === "done") {
      reportBootstrap?.clearForReport(id);
      clearInitialReport(id);
    }
  } catch (e: unknown) {
    if (generation !== undefined && generation !== reportLoadGeneration) {
      return;
    }
    if (normalizeReportId(id) !== currentRouteReportId()) {
      return;
    }
    loadErr.value =
      e instanceof ApiRequestError
        ? (e.detail ?? e.message)
        : "加载报告失败";
  } finally {
    refreshing.value = false;
  }
}

function applyReportToForm(data: FullReportResponse) {
  const inp = data.input as Record<string, unknown>;
  const mode = (inp.input_mode as string) || "按阳历";
  form.value.input_mode = mode === "按阴历" ? "按阴历" : "按阳历";
  form.value.gender = (inp.gender as "男" | "女") || "男";
  form.value.use_lunar = Boolean(inp.use_lunar ?? true);
  if (form.value.input_mode === "按阳历") {
    const solar = inp.solar as Record<string, number> | undefined;
    if (solar) {
      form.value.solar_date = `${solar.year}-${String(solar.month).padStart(2, "0")}-${String(solar.day).padStart(2, "0")}`;
      form.value.solar_time = `${String(solar.hour).padStart(2, "0")}:${String(solar.minute ?? 0).padStart(2, "0")}`;
    }
  } else {
    const lunar = inp.lunar as Record<string, unknown> | undefined;
    if (lunar) {
      form.value.lunar_year = Number(lunar.year);
      form.value.lunar_month = Number(lunar.month);
      form.value.lunar_day = Number(lunar.day);
      form.value.leap_month = Boolean(lunar.leap_month);
      form.value.shi_chen_label = String(lunar.shi_chen_label || SHI_CHEN_OPTIONS[5]);
    }
  }
}

watch(
  () => {
    const raw = props.reportId || String(vueRoute.params.reportId || "");
    return raw ? normalizeReportId(raw) : "";
  },
  async (id) => {
    if (!id) {
      report.value = null;
      loadErr.value = "";
      return;
    }
    reportLoadGeneration += 1;
    const myGen = reportLoadGeneration;
    paipanViewTab.value = "bazi";
    stopKlinePoll();
    stopProPoll();
    const initial =
      reportBootstrap?.peekForReport(id) ??
      readInitialReport(id) ??
      readHistoryInitialReport(id);
    if (initial) {
      report.value = initial;
      applyReportToForm(initial);
    } else {
      report.value = null;
    }
    await loadReport(id, { generation: myGen });
    if (myGen !== reportLoadGeneration) return;
    if (report.value) applyReportToForm(report.value);
  },
  { immediate: true },
);

watch(reportSubTab, () => {
  const raw = props.reportId || String(vueRoute.params.reportId || "");
  const id = raw ? normalizeReportId(raw) : "";
  if (!id || !report.value) return;
  if (reportSubTab.value === "kline") {
    void runKlineTabFlow();
  } else {
    stopKlinePoll();
  }
  if (reportSubTab.value === "pro") {
    void runProAnalysisTabFlow();
  } else {
    stopProPoll();
  }
});

/** 用稳定字符串作依赖，禁止每次返回新数组（否则会随每次 GET 重复触发 runKlineTabFlow） */
watch(
  () => {
    if (reportSubTab.value !== "kline" || !report.value) return "";
    const r = report.value;
    const n = Array.isArray(r.chartPoints) ? r.chartPoints.length : -1;
    return `${r.status}|${r.klineStatus ?? ""}|${n}`;
  },
  (key, prev) => {
    if (reportSubTab.value !== "kline" || !key) return;
    if (key === prev) return;
    void runKlineTabFlow();
  },
);

watch(
  () => {
    if (reportSubTab.value !== "pro" || !report.value) return "";
    const r = report.value;
    const t = (r.proAnalysisText || "").length;
    return `${r.status}|${r.proAnalysisStatus ?? ""}|${t}`;
  },
  (key, prev) => {
    if (reportSubTab.value !== "pro" || !key) return;
    if (key === prev) return;
    void runProAnalysisTabFlow();
  },
);

/** 主报告就绪后：idle 且无点需 POST 启动；pending 时轮询直至 done/error */
function klineTabNeedsWork(r: FullReportResponse): boolean {
  if (r.status !== "done") return false;
  if (r.klineStatus === "done" || r.klineStatus === "error") return false;
  const pts = r.chartPoints;
  return !Array.isArray(pts) || pts.length === 0;
}

async function runKlineTabFlow() {
  const raw = props.reportId || String(vueRoute.params.reportId || "");
  const id = raw ? normalizeReportId(raw) : "";
  const r = report.value;
  if (!id || !r) return;
  if (!klineTabNeedsWork(r)) {
    klineTabErr.value = "";
    stopKlinePoll();
    return;
  }
  klineTabErr.value = "";
  if (r.klineStatus !== "pending") {
    try {
      await startReportKline(id);
      await loadReport(id);
    } catch (e: unknown) {
      klineTabErr.value =
        e instanceof ApiRequestError
          ? (e.detail ?? e.message)
          : "无法启动人生K线生成";
      return;
    }
  }
  startKlinePoll(id);
}

function stopKlinePoll() {
  if (klinePollTimer != null) {
    window.clearInterval(klinePollTimer);
    klinePollTimer = null;
  }
  klinePollReportId = "";
}

function startKlinePoll(id: string) {
  if (klinePollTimer != null && klinePollReportId === id) {
    return;
  }
  stopKlinePoll();
  klinePollReportId = id;
  void loadReport(id);
  klinePollTimer = window.setInterval(async () => {
    await loadReport(id);
    const x = report.value;
    if (!x || x.klineStatus !== "pending") {
      stopKlinePoll();
    }
  }, KLINE_POLL_INTERVAL_MS);
}

/** 专业分析：主报告就绪后 idle 需 POST 启动；pending 时轮询直至 done/error */
function proAnalysisTabNeedsWork(r: FullReportResponse): boolean {
  if (r.status !== "done") return false;
  if (r.proAnalysisStatus === "done" || r.proAnalysisStatus === "error") return false;
  const txt = r.proAnalysisText;
  if (typeof txt === "string" && txt.trim().length > 0) return false;
  return true;
}

async function runProAnalysisTabFlow() {
  const raw = props.reportId || String(vueRoute.params.reportId || "");
  const id = raw ? normalizeReportId(raw) : "";
  const r = report.value;
  if (!id || !r) return;
  if (!proAnalysisTabNeedsWork(r)) {
    proAnalysisTabErr.value = "";
    stopProPoll();
    return;
  }
  proAnalysisTabErr.value = "";
  if (r.proAnalysisStatus !== "pending") {
    try {
      await startReportProAnalysis(id);
      await loadReport(id);
    } catch (e: unknown) {
      proAnalysisTabErr.value =
        e instanceof ApiRequestError
          ? (e.detail ?? e.message)
          : "无法启动命理师专业分析";
      return;
    }
  }
  startProPoll(id);
}

function stopProPoll() {
  if (proPollTimer != null) {
    window.clearInterval(proPollTimer);
    proPollTimer = null;
  }
  proPollReportId = "";
}

function startProPoll(id: string) {
  if (proPollTimer != null && proPollReportId === id) {
    return;
  }
  stopProPoll();
  proPollReportId = id;
  void loadReport(id);
  proPollTimer = window.setInterval(async () => {
    await loadReport(id);
    const x = report.value;
    if (!x || x.proAnalysisStatus !== "pending") {
      stopProPoll();
    }
  }, PRO_ANALYSIS_POLL_INTERVAL_MS);
}

const siZhu = computed(() => (report.value?.core?.["四柱"] as Record<string, string>) || {});

function klineNum(it: Record<string, unknown>, ...keys: string[]): number {
  for (const k of keys) {
    const v = it[k];
    if (v != null && v !== "") {
      const n = Number(v);
      if (!Number.isNaN(n)) return n;
    }
  }
  return 0;
}

function klineStr(it: Record<string, unknown>, ...keys: string[]): string {
  for (const k of keys) {
    const v = it[k];
    if (v != null && v !== "") return String(v);
  }
  return "";
}

/** DeepSeek 返回多为 camelCase，兼容 PascalCase / snake_case */
const klinePoints = computed(() => {
  const raw = report.value?.chartPoints;
  if (!Array.isArray(raw)) return [];
  return raw
    .map((x) => {
      if (!x || typeof x !== "object") return null;
      const it = x as Record<string, unknown>;
      return {
        age: klineNum(it, "age", "Age", "虚岁"),
        year: klineNum(it, "year", "Year", "公历年"),
        daYun: klineStr(it, "daYun", "DaYun", "da_yun", "大运"),
        ganZhi: klineStr(it, "ganZhi", "GanZhi", "gan_zhi", "流年", "干支"),
        open: klineNum(it, "open", "Open"),
        close: klineNum(it, "close", "Close"),
        high: klineNum(it, "high", "High"),
        low: klineNum(it, "low", "Low"),
        score: klineNum(it, "score", "Score"),
        reason: klineStr(it, "reason", "Reason", "详批"),
      };
    })
    .filter((x) => x && x.age > 0 && x.year > 0) as Array<{
      age: number;
      year: number;
      daYun: string;
      ganZhi: string;
      open: number;
      close: number;
      high: number;
      low: number;
      score: number;
      reason: string;
    }>;
});

function goHome() {
  retestDialogOpen.value = false;
  void router.push({ name: "input" });
}

onBeforeUnmount(() => {
  stopKlinePoll();
  stopProPoll();
});
</script>

<template>
  <div class="relative pb-[max(6rem,calc(env(safe-area-inset-bottom,0px)+5.5rem))] sm:pb-24">
    <div v-if="showFullLoading" class="text-center text-sm text-china-indigo">加载报告中...</div>
    <p v-else-if="loadErr && !coreReady" class="font-bold text-china-vermilion">{{ loadErr }}</p>

    <main v-else-if="coreReady" class="grid w-full gap-3.5">
      <p v-if="report.status === 'pending'" class="text-sm text-china-indigo">
        完整报告生成中，请稍候…（可在上方「排盘结果」中切换四柱与紫微；人生K线与命理师专业分析请在下栏打开对应标签，由
        DeepSeek 单独生成）
      </p>
      <p v-else-if="report.status === 'error'" class="text-sm text-china-vermilion">生成失败：{{ report.error || "未知错误" }}</p>
      <p v-if="refreshing" class="text-xs text-china-indigo/80">数据刷新中...</p>
      <TabsRoot
        v-model="paipanViewTab"
        :unmount-on-hide="false"
        class="card overflow-hidden p-0"
      >
        <div
          class="flex flex-col gap-2 border-b border-china-mist bg-china-paper/90 px-2 pt-2 sm:flex-row sm:items-end sm:justify-between sm:gap-3 sm:px-3"
        >
          <h2 class="guo-title text-base text-china-indigo sm:text-lg">排盘结果</h2>
          <TabsList class="flex min-w-0 shrink-0 gap-1 overflow-x-auto" aria-label="排盘结果视图">
            <TabsTrigger value="bazi" :class="paipanTabTriggerClass">四柱排盘</TabsTrigger>
            <TabsTrigger value="ziwei" :class="paipanTabTriggerClass">紫微斗数星盘</TabsTrigger>
          </TabsList>
        </div>
        <TabsContent value="bazi" class="p-2 focus:outline-none md:p-4" tabindex="0">
          <SiZhuCard
            embedded-in-paipan
            :si-zhu="siZhu"
            :ri-zhu="report.core?.日主"
            :shen-sha="report.core?.神煞"
            :birth-input="report.core?.输入"
            :gender-fallback="String(report.input?.gender ?? '男')"
            :ming-gong="String(report.core?.命宫 ?? '')"
            :ming-gong-note="String(report.core?.命宫简述 ?? '')"
            :da-yun-list="Array.isArray(report.core?.大运) ? report.core.大运 : []"
            :da-yun-yearly-map="(report.core?.大运逐年分析 as Record<string, Array<Record<string, unknown>>>) ?? {}"
            :shi-shen-bundle="report.core?.四柱十神"
            :si-zhu-na-yin="report.core?.四柱纳音 ?? null"
            :chart-ge-ju="String(report.core?.格局 ?? '')"
            :chart-wang-shuai="String(report.core?.旺衰 ?? '')"
            :chart-wang-shuai-score="report.core?.旺衰得分 ?? null"
            :chart-yong-shen="String(report.core?.用神 ?? '')"
            :chart-di-zhi-xing-chong-he-hai-po="String(report.core?.地支刑冲合害破 ?? '')"
          />
        </TabsContent>
        <TabsContent value="ziwei" class="p-3.5 focus:outline-none" tabindex="0">
          <ZiWeiPanel
            :ziwei="report.ziwei ?? undefined"
            :ziwei-prompt-text="report.ziweiPromptText"
          />
        </TabsContent>
      </TabsRoot>
      <TabsRoot
        v-model="reportSubTab"
        :unmount-on-hide="false"
        class="card overflow-hidden p-0"
      >
        <TabsList
          class="flex min-w-0 overflow-x-auto border-b border-china-mist bg-china-paper/90 px-2 pt-2"
          aria-label="报告详情"
        >
          <TabsTrigger value="text" :class="tabTriggerClass">
            完整报告
          </TabsTrigger>
          <TabsTrigger value="pro" :class="tabTriggerClass">
            命理师专业分析结果
          </TabsTrigger>
          <TabsTrigger value="luck" :class="tabTriggerClass">
            当前大运
          </TabsTrigger>
          <TabsTrigger value="kline" :class="tabTriggerClass">
            人生K线
          </TabsTrigger>
        </TabsList>
        <TabsContent value="text" class="p-3.5 focus:outline-none" tabindex="0">
          <p v-if="!report.reportText" class="text-sm text-china-indigo">完整报告生成中...</p>
          <ReportTextCard v-else embedded :text="report.reportText || ''" />
        </TabsContent>
        <TabsContent value="pro" class="p-3.5 focus:outline-none" tabindex="0">
          <p v-if="report.status !== 'done'" class="mb-2 text-sm text-china-indigo">请先等待完整报告就绪后再查看命理师专业分析。</p>
          <p v-else-if="proAnalysisTabErr" class="mb-2 text-sm text-china-vermilion">{{ proAnalysisTabErr }}</p>
          <p v-else-if="report.proAnalysisStatus === 'error'" class="mb-2 text-sm text-china-vermilion">
            命理师专业分析生成失败：{{ report.proAnalysisError || "未知错误" }}
          </p>
          <template
            v-else-if="!report.proAnalysisText?.trim() && report.proAnalysisStatus === 'pending'"
          >
            <div
              class="mb-3 rounded-xl border border-china-mist/80 bg-china-paper/90 p-3 shadow-guo-sm"
            >
              <p class="mb-1 text-sm font-semibold text-china-indigo">
                {{ llmPhaseLabel(report.proAnalysisProgress) }}
              </p>
              <p class="mb-2 text-xs text-china-indigo/75">
                已累积约
                <span class="font-mono font-semibold text-china-vermilion">{{
                  report.proAnalysisProgress?.chars ?? 0
                }}</span>
                字符
              </p>
              <div class="h-2 w-full overflow-hidden rounded-full bg-china-mist">
                <div
                  class="h-full rounded-full bg-gradient-to-r from-china-vermilion/85 to-china-amber/75 transition-[width] duration-500 ease-out"
                  :style="{ width: llmProgressBarWidth(report.proAnalysisProgress) + '%' }"
                />
              </div>
              <p class="mt-2 text-xs text-china-indigo/55">
                DeepSeek 流式输出中，进度由服务端写入、本页自动刷新。
              </p>
            </div>
          </template>
          <p
            v-else-if="!report.proAnalysisText?.trim() && report.proAnalysisStatus === 'done'"
            class="mb-2 text-sm text-china-indigo"
          >
            未收到有效分析正文（请检查 DEEPSEEK_API_KEY 与网络）。
          </p>
          <p v-else-if="!report.proAnalysisText?.trim()" class="mb-2 text-sm text-china-indigo">正在准备命理师专业分析…</p>
          <ReportTextCard v-if="report.proAnalysisText?.trim()" embedded :text="report.proAnalysisText || ''" />
        </TabsContent>
        <TabsContent value="luck" class="p-3.5 focus:outline-none" tabindex="0">
          <p v-if="!report.luckYears?.length" class="text-sm text-china-indigo">当前大运生成中...</p>
          <LuckYearsPanel v-else embedded :items="report.luckYears as any[]" />
        </TabsContent>
        <TabsContent value="kline" class="p-3.5 focus:outline-none" tabindex="0">
          <p v-if="report.status !== 'done'" class="mb-2 text-sm text-china-indigo">请先等待完整报告就绪后再查看人生K线。</p>
          <p v-else-if="klineTabErr" class="mb-2 text-sm text-china-vermilion">{{ klineTabErr }}</p>
          <p v-else-if="report.klineStatus === 'error'" class="mb-2 text-sm text-china-vermilion">
            人生K线生成失败：{{ report.klineError || "未知错误" }}
          </p>
          <template v-else-if="!klinePoints.length && report.klineStatus === 'pending'">
            <div
              class="mb-3 rounded-xl border border-china-mist/80 bg-china-paper/90 p-3 shadow-guo-sm"
            >
              <p class="mb-1 text-sm font-semibold text-china-indigo">
                {{ llmPhaseLabel(report.klineProgress) }}
              </p>
              <p class="mb-2 text-xs text-china-indigo/75">
                已累积约
                <span class="font-mono font-semibold text-china-vermilion">{{
                  report.klineProgress?.chars ?? 0
                }}</span>
                字符（JSON 含 100 年 chartPoints）
              </p>
              <div class="h-2 w-full overflow-hidden rounded-full bg-china-mist">
                <div
                  class="h-full rounded-full bg-gradient-to-r from-china-vermilion/85 to-china-jade/70 transition-[width] duration-500 ease-out"
                  :style="{ width: llmProgressBarWidth(report.klineProgress) + '%' }"
                />
              </div>
              <p class="mt-2 text-xs text-china-indigo/55">
                DeepSeek 生成人生 K 线数据中，进度由服务端写入、本页自动刷新。
              </p>
            </div>
          </template>
          <p v-else-if="!klinePoints.length && report.klineStatus === 'done'" class="mb-2 text-sm text-china-indigo">
            未解析到有效 K 线点位（请检查 DEEPSEEK_API_KEY、模型输出或网络）。
          </p>
          <p v-else-if="!klinePoints.length" class="mb-2 text-sm text-china-indigo">正在准备人生K线…</p>
          <LifeKLineChart :points="klinePoints" />
        </TabsContent>
      </TabsRoot>
    </main>

    <button
      type="button"
      :class="fabClass"
      class="bottom-[max(0.75rem,env(safe-area-inset-bottom,0px))] right-3 sm:bottom-6 sm:right-6"
      @click="retestDialogOpen = true"
    >
      再测一次
    </button>

    <DialogRoot v-model:open="retestDialogOpen">
      <DialogPortal>
        <DialogOverlay :class="dialogOverlayClass" />
        <DialogContent :class="dialogContentClass">
          <DialogTitle class="guo-title mb-3 text-lg">再测一次</DialogTitle>
          <p class="mb-3 text-sm text-china-indigo">将回到输入页重新排盘。当前报告仍可通过地址栏中的报告 ID 刷新后重新打开。</p>
          <div class="mt-4 flex justify-end gap-2 border-t border-china-mist pt-3">
            <DialogClose type="button" class="border-china-mist">取消</DialogClose>
            <button type="button" class="rounded-xl border-2 border-china-vermilion bg-china-vermilion px-4 py-2 text-sm font-bold text-white shadow-guo-sm" @click="goHome">
              去首页
            </button>
          </div>
        </DialogContent>
      </DialogPortal>
    </DialogRoot>
  </div>
</template>
