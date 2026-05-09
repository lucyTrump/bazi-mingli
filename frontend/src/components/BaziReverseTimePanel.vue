<script setup lang="ts">
import { computed, ref } from "vue";
import { CheckboxIndicator, CheckboxRoot, Separator } from "reka-ui";
import { DI_ZHI_OPTIONS, TIAN_GAN_OPTIONS } from "../constants/baziUi";
import { ApiRequestError, reverseFromPillars } from "../services/api";
import type { ReverseFromPillarsMatch } from "../services/api";

const birthYear = ref(1990);
const nianGan = ref("");
const nianZhi = ref("");
const yueGan = ref("");
const yueZhi = ref("");
const riGan = ref("");
const riZhi = ref("");
const shiGan = ref("");
const shiZhi = ref("");
const useLunar = ref(true);
const expandAdjacent = ref(false);

const loading = ref(false);
const err = ref("");
const hint = ref("");
const matches = ref<ReverseFromPillarsMatch[]>([]);
const yearsSearched = ref<number[]>([]);

const pillarSelectClass =
  "min-w-0 flex-1 rounded-xl border border-china-mist bg-white/85 px-1 py-1.5 text-sm text-china-ink shadow-guo-sm focus:border-china-vermilion/40 focus:outline-none focus:ring-1 focus:ring-china-vermilion/30";

function gz(gan: string, zhi: string): string {
  return `${gan}${zhi}`;
}

const canSubmit = computed(() => {
  return (
    nianGan.value &&
    nianZhi.value &&
    yueGan.value &&
    yueZhi.value &&
    riGan.value &&
    riZhi.value &&
    shiGan.value &&
    shiZhi.value &&
    birthYear.value >= 1900 &&
    birthYear.value <= 2100
  );
});

async function runReverse() {
  err.value = "";
  hint.value = "";
  matches.value = [];
  yearsSearched.value = [];
  if (!canSubmit.value) {
    err.value = "请完整选择四柱天干地支，并填写公历出生年。";
    return;
  }
  loading.value = true;
  try {
    const res = await reverseFromPillars({
      birth_year: birthYear.value,
      年柱: gz(nianGan.value, nianZhi.value),
      月柱: gz(yueGan.value, yueZhi.value),
      日柱: gz(riGan.value, riZhi.value),
      时柱: gz(shiGan.value, shiZhi.value),
      use_lunar: useLunar.value,
      expand_adjacent_years: expandAdjacent.value,
    });
    matches.value = res.matches || [];
    hint.value = res.hint || "";
    yearsSearched.value = res.yearsSearched || [];
  } catch (e: unknown) {
    err.value =
      e instanceof ApiRequestError
        ? (e.detail ?? e.message)
        : e instanceof Error
          ? e.message
          : "反推失败";
  } finally {
    loading.value = false;
  }
}

function lunarText(m: ReverseFromPillarsMatch): string {
  const L = m.lunar || {};
  return String(L["文本"] ?? "").trim() || "—";
}
</script>

<template>
  <div class="card relative mt-4 grid gap-3">
    <div class="flex flex-wrap items-baseline justify-between gap-2">
      <h2 class="font-seal text-lg text-china-ink" style="letter-spacing: 0.1em">
        四柱推时间
      </h2>
      <span class="max-w-full text-[11px] text-china-indigo/75">已知四柱与公历出生年，反查可能的阳历、阴历时刻</span>
    </div>
    <Separator class="h-px bg-china-mist/70" />

    <div class="grid gap-2">
      <label class="text-[13px] font-medium text-china-indigo">公历出生年</label>
      <input
        v-model.number="birthYear"
        type="number"
        min="1900"
        max="2100"
        class="max-w-[10rem]"
      >
    </div>

    <div class="grid gap-2 sm:grid-cols-2">
      <div class="flex flex-wrap items-center gap-2">
        <span class="w-10 shrink-0 text-[13px] font-medium text-china-indigo">年柱</span>
        <select v-model="nianGan" :class="pillarSelectClass" aria-label="年柱天干">
          <option value="">干</option>
          <option v-for="g in TIAN_GAN_OPTIONS" :key="g" :value="g">{{ g }}</option>
        </select>
        <select v-model="nianZhi" :class="pillarSelectClass" aria-label="年柱地支">
          <option value="">支</option>
          <option v-for="z in DI_ZHI_OPTIONS" :key="z" :value="z">{{ z }}</option>
        </select>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <span class="w-10 shrink-0 text-[13px] font-medium text-china-indigo">月柱</span>
        <select v-model="yueGan" :class="pillarSelectClass" aria-label="月柱天干">
          <option value="">干</option>
          <option v-for="g in TIAN_GAN_OPTIONS" :key="g" :value="g">{{ g }}</option>
        </select>
        <select v-model="yueZhi" :class="pillarSelectClass" aria-label="月柱地支">
          <option value="">支</option>
          <option v-for="z in DI_ZHI_OPTIONS" :key="z" :value="z">{{ z }}</option>
        </select>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <span class="w-10 shrink-0 text-[13px] font-medium text-china-indigo">日柱</span>
        <select v-model="riGan" :class="pillarSelectClass" aria-label="日柱天干">
          <option value="">干</option>
          <option v-for="g in TIAN_GAN_OPTIONS" :key="g" :value="g">{{ g }}</option>
        </select>
        <select v-model="riZhi" :class="pillarSelectClass" aria-label="日柱地支">
          <option value="">支</option>
          <option v-for="z in DI_ZHI_OPTIONS" :key="z" :value="z">{{ z }}</option>
        </select>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <span class="w-10 shrink-0 text-[13px] font-medium text-china-indigo">时柱</span>
        <select v-model="shiGan" :class="pillarSelectClass" aria-label="时柱天干">
          <option value="">干</option>
          <option v-for="g in TIAN_GAN_OPTIONS" :key="g" :value="g">{{ g }}</option>
        </select>
        <select v-model="shiZhi" :class="pillarSelectClass" aria-label="时柱地支">
          <option value="">支</option>
          <option v-for="z in DI_ZHI_OPTIONS" :key="z" :value="z">{{ z }}</option>
        </select>
      </div>
    </div>

    <label class="flex cursor-pointer items-center gap-2.5 rounded-sm py-1 pl-0.5 pr-1 hover:bg-china-mist/25">
      <CheckboxRoot
        v-model="useLunar"
        :class="[
          'flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-sm border-2 border-china-mist bg-white outline-none transition-colors',
          'focus-visible:ring-2 focus-visible:ring-china-vermilion focus-visible:ring-offset-2 focus-visible:ring-offset-china-paper',
          'data-[state=checked]:border-china-vermilion data-[state=checked]:bg-china-vermilion',
        ]"
      >
        <CheckboxIndicator class="flex h-full w-full items-center justify-center text-white">
          <span class="text-[12px] font-bold leading-none">✓</span>
        </CheckboxIndicator>
      </CheckboxRoot>
      <span class="text-[13px] text-china-ink">按节气排盘（与上方排盘一致，推荐）</span>
    </label>

    <label class="flex cursor-pointer items-center gap-2.5 rounded-sm py-1 pl-0.5 pr-1 hover:bg-china-mist/25">
      <CheckboxRoot
        v-model="expandAdjacent"
        :class="[
          'flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-sm border-2 border-china-mist bg-white outline-none transition-colors',
          'focus-visible:ring-2 focus-visible:ring-china-vermilion focus-visible:ring-offset-2 focus-visible:ring-offset-china-paper',
          'data-[state=checked]:border-china-vermilion data-[state=checked]:bg-china-vermilion',
        ]"
      >
        <CheckboxIndicator class="flex h-full w-full items-center justify-center text-white">
          <span class="text-[12px] font-bold leading-none">✓</span>
        </CheckboxIndicator>
      </CheckboxRoot>
      <span class="text-[13px] text-china-ink">无结果时同时搜索相邻两个公历年（立春前后年柱可能跨年）</span>
    </label>

    <button
      type="button"
      class="primary w-full sm:w-auto"
      :disabled="loading || !canSubmit"
      @click="runReverse"
    >
      {{ loading ? "正在枚举推算…" : "反推出生时刻" }}
    </button>

    <p v-if="err" class="text-sm font-bold text-china-vermilion">{{ err }}</p>
    <p v-if="hint" class="text-sm leading-relaxed text-china-indigo">{{ hint }}</p>
    <p v-if="yearsSearched.length && !loading" class="text-[11px] text-china-indigo/70">
      检索公历年：{{ yearsSearched.join("、") }}
    </p>

    <template v-if="matches.length">
      <Separator class="h-px bg-china-mist/70" />
      <p class="text-[13px] font-medium text-china-indigo">候选时刻（同一时辰内多整点可能均符合）</p>
      <ul class="grid gap-2">
        <li
          v-for="(m, i) in matches"
          :key="i"
          class="rounded-xl border border-china-mist/80 bg-white/70 px-3 py-2.5 text-sm shadow-guo-sm"
        >
          <div class="font-medium text-china-ink">
            阳历：{{ m.solarText }}
          </div>
          <div class="mt-1 text-china-indigo">
            阴历：{{ lunarText(m) }}
          </div>
        </li>
      </ul>
    </template>
  </div>
</template>
