<script setup lang="ts">
import { inject, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import BaziPredictForm from "../components/BaziPredictForm.vue";
import BaziReverseTimePanel from "../components/BaziReverseTimePanel.vue";
import { ApiRequestError, createReport } from "../services/api";
import type { GenerateReportRequest } from "../types/report";
import { reportCreateBootstrapKey } from "../providers/reportCreateBootstrap";
import { buildAstrolabeForCreateReport } from "../utils/iztroChart";
import { getOrCreateGuestId } from "../utils/guestId";
import { storeInitialReport } from "../utils/reportInitial";
import { rememberLastReportId } from "../utils/reportStorage";

const router = useRouter();
const reportBootstrap = inject(reportCreateBootstrapKey);

const form = reactive({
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

const loading = ref(false);
const err = ref("");

function parsePayload(): GenerateReportRequest {
  if (form.input_mode === "按阳历") {
    const [y, m, d] = form.solar_date.split("-").map((x) => Number(x));
    const [hh, mm] = form.solar_time.split(":").map((x) => Number(x));
    return {
      input_mode: form.input_mode,
      gender: form.gender,
      use_lunar: form.use_lunar,
      solar: { year: y, month: m, day: d, hour: hh, minute: mm },
    };
  }
  return {
    input_mode: form.input_mode,
    gender: form.gender,
    use_lunar: form.use_lunar,
    lunar: {
      year: form.lunar_year,
      month: form.lunar_month,
      day: form.lunar_day,
      leap_month: form.leap_month,
      shi_chen_label: form.shi_chen_label,
    },
  };
}

async function runGenerate() {
  loading.value = true;
  err.value = "";
  try {
    const guestId = getOrCreateGuestId();
    let ziwei: Record<string, unknown>;
    try {
      ziwei = buildAstrolabeForCreateReport({
        input_mode: form.input_mode,
        gender: form.gender,
        solar_date: form.solar_date,
        solar_time: form.solar_time,
        lunar_year: form.lunar_year,
        lunar_month: form.lunar_month,
        lunar_day: form.lunar_day,
        leap_month: form.leap_month,
        shi_chen_label: form.shi_chen_label,
      });
    } catch (ze: unknown) {
      err.value =
        ze instanceof Error
          ? `紫微排盘失败：${ze.message}`
          : "紫微排盘失败，请检查出生日期与时辰";
      return;
    }
    const data = await createReport({
      ...parsePayload(),
      guestId,
      ziwei,
    });
    rememberLastReportId(data.reportId);
    reportBootstrap?.setFromCreate(data);
    storeInitialReport(data.reportId, data);
    await router.push({
      name: "report",
      params: { reportId: data.reportId },
    });
  } catch (e: unknown) {
    err.value =
      e instanceof ApiRequestError
        ? (e.detail ?? e.message)
        : e instanceof Error
          ? e.message
          : "生成失败";
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="relative pb-[max(6rem,calc(env(safe-area-inset-bottom,0px)+5.5rem))] sm:pb-24">
    <div class="mx-auto w-full max-w-md">
      <p v-if="err" class="mb-3 font-bold text-china-vermilion">{{ err }}</p>
      <div class="card relative grid gap-3">
        <span
          class="pointer-events-none select-none absolute right-3 top-2.5 font-seal text-[11px] tracking-[0.35em] text-china-vermilion/35"
          aria-hidden="true"
        >印</span>
        <BaziPredictForm :form="form" :loading="loading" @generate="runGenerate" />
      </div>
      <BaziReverseTimePanel />
    </div>
  </div>
</template>
