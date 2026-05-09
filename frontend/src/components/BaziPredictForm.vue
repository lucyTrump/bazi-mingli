<script setup lang="ts">
import {
  CheckboxIndicator,
  CheckboxRoot,
  RadioGroupIndicator,
  RadioGroupItem,
  RadioGroupRoot,
  Separator,
} from "reka-ui";
import SolarDateTimePicker from "./SolarDateTimePicker.vue";
import { GENDERS, INPUT_MODES, LUNAR_MONTH_OPTIONS, RADIO_ITEM_CLASS, SHI_CHEN_OPTIONS } from "../constants/baziUi";
import type { BaziPredictFormState } from "../types/baziForm";

withDefaults(
  defineProps<{
    form: BaziPredictFormState;
    loading: boolean;
    /** 弹窗内可设为 false，避免与 Dialog 标题重复 */
    showHeader?: boolean;
  }>(),
  { showHeader: true },
);

const emit = defineEmits<{
  generate: [];
}>();
</script>

<template>
  <div class="grid gap-3">
    <template v-if="showHeader">
      <h2 class="guo-title text-2xl">四柱与紫微排盘</h2>
      <p class="text-[12px] leading-snug text-china-indigo/70">
        提交后将同时推算四柱并尝试用 iztro 安紫微斗数命盘；紫微数据随报告保存，可在报告页「排盘结果」中与四柱切换查看。
      </p>
      <Separator class="h-px bg-china-mist/70" />
    </template>

    <div class="grid gap-1.5">
      <span class="text-[13px] font-medium text-china-indigo">输入方式</span>
      <RadioGroupRoot v-model="form.input_mode" class="flex gap-2" orientation="vertical">
        <label
          v-for="m in INPUT_MODES"
          :key="m"
          class="flex cursor-pointer items-center gap-2.5 rounded-sm py-0.5 pl-0.5 pr-1 hover:bg-china-mist/30"
        >
          <RadioGroupItem :value="m" :class="RADIO_ITEM_CLASS">
            <RadioGroupIndicator class="flex items-center justify-center">
              <span class="block h-2 w-2 rounded-full bg-white" />
            </RadioGroupIndicator>
          </RadioGroupItem>
          <span class="text-[13px] text-china-ink">{{ m }}</span>
        </label>
      </RadioGroupRoot>
    </div>

    <template v-if="form.input_mode === '按阳历'">
      <label>阳历日期时间</label>
      <SolarDateTimePicker v-model:date="form.solar_date" v-model:time="form.solar_time" />
    </template>
    <template v-else>
      <div class="grid grid-cols-3 gap-2">
        <div class="grid min-w-0 gap-1">
          <label class="text-[13px] font-medium text-china-indigo">农历年</label>
          <input v-model.number="form.lunar_year" type="number" class="min-w-0" />
        </div>
        <div class="grid min-w-0 gap-1">
          <label class="text-[13px] font-medium text-china-indigo">农历月</label>
          <select v-model.number="form.lunar_month" class="min-w-0">
            <option v-for="opt in LUNAR_MONTH_OPTIONS" :key="opt.value" :value="opt.value">
              {{ opt.label }}
            </option>
          </select>
        </div>
        <div class="grid min-w-0 gap-1">
          <label class="text-[13px] font-medium text-china-indigo">农历日</label>
          <input v-model.number="form.lunar_day" type="number" class="min-w-0" />
        </div>
      </div>
      <label class="flex cursor-pointer items-center gap-2.5 rounded-sm py-0.5 pl-0.5 pr-1 hover:bg-china-mist/30">
        <CheckboxRoot
          v-model="form.leap_month"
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
        <span class="text-[13px] text-china-ink">闰月</span>
      </label>
      <label>时辰</label>
      <select v-model="form.shi_chen_label">
        <option v-for="x in SHI_CHEN_OPTIONS" :key="x" :value="x">{{ x }}</option>
      </select>
    </template>

    <div class="grid gap-1.5">
      <span class="text-[13px] font-medium text-china-indigo">性别</span>
      <RadioGroupRoot v-model="form.gender" class="flex flex-row flex-wrap gap-4" orientation="horizontal">
        <label
          v-for="g in GENDERS"
          :key="g"
          class="flex cursor-pointer items-center gap-2.5 rounded-sm py-0.5 pl-0.5 pr-1 hover:bg-china-mist/30"
        >
          <RadioGroupItem :value="g" :class="RADIO_ITEM_CLASS">
            <RadioGroupIndicator class="flex items-center justify-center">
              <span class="block h-2 w-2 rounded-full bg-white" />
            </RadioGroupIndicator>
          </RadioGroupItem>
          <span class="text-[13px] text-china-ink">{{ g }}</span>
        </label>
      </RadioGroupRoot>
    </div>
    <label class="flex cursor-pointer items-center gap-2 text-[13px] text-china-indigo">
      <input
        v-model="form.use_lunar"
        type="checkbox"
        class="h-4 w-4 rounded-sm border-china-mist accent-china-vermilion focus:ring-china-vermilion focus:ring-offset-china-paper"
      />
      按节气排盘
    </label>

    <div class="mt-1">
      <button type="button" class="primary w-full" :disabled="loading" @click="emit('generate')">
        {{ loading ? "生成中..." : "生成报告" }}
      </button>
    </div>
  </div>
</template>
