<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { VueDatePicker } from "@vuepic/vue-datepicker";
import { zhCN } from "date-fns/locale";

const props = defineProps<{
  /** YYYY-MM-DD */
  date: string;
  /** HH:MM */
  time: string;
}>();

const emit = defineEmits<{
  "update:date": [value: string];
  "update:time": [value: string];
}>();

function pad2(n: number): string {
  return String(n).padStart(2, "0");
}

function fromParts(date: string, time: string): Date {
  const [y, m, d] = date.split("-").map((x) => Number(x));
  const [hh, mm] = time.split(":").map((x) => Number(x));
  if (!y || !m || !d) return new Date();
  return new Date(y, (m || 1) - 1, d || 1, hh || 0, mm || 0, 0, 0);
}

function toDateStr(dt: Date): string {
  return `${dt.getFullYear()}-${pad2(dt.getMonth() + 1)}-${pad2(dt.getDate())}`;
}

function toTimeStr(dt: Date): string {
  return `${pad2(dt.getHours())}:${pad2(dt.getMinutes())}`;
}

const model = ref<Date | null>(fromParts(props.date, props.time));

watch(
  () => [props.date, props.time] as const,
  ([d, t]) => {
    const next = fromParts(d, t);
    if (Number.isNaN(next.getTime())) return;
    if (!model.value || next.getTime() !== model.value.getTime()) model.value = next;
  },
);

watch(model, (dt) => {
  if (!(dt instanceof Date) || Number.isNaN(dt.getTime())) return;
  const d = toDateStr(dt);
  const t = toTimeStr(dt);
  if (d !== props.date) emit("update:date", d);
  if (t !== props.time) emit("update:time", t);
});

const display = computed(() => `${props.date} ${props.time}`);

function formatDisplay(dt: Date): string {
  if (!(dt instanceof Date) || Number.isNaN(dt.getTime())) return display.value;
  return `${toDateStr(dt)} ${toTimeStr(dt)}`;
}
</script>

<template>
  <VueDatePicker
    v-model="model"
    :locale="zhCN"
    :teleport="true"
    :enable-time-picker="true"
    :time-picker-inline="true"
    :auto-apply="true"
    :clearable="false"
    :month-change-on-scroll="false"
    :prevent-min-max-navigation="false"
    :format="formatDisplay"
    :is-mobile="true"
    input-class-name="!w-full !rounded-xl !border !border-china-mist !bg-white/85 !px-2.5 !py-2 !text-[13px] !text-china-ink !shadow-guo-sm focus:!shadow-guo focus:!border-china-vermilion/40"
    menu-class-name="!rounded-2xl !border !border-china-mist !bg-china-paper/95 !shadow-guo"
  />
</template>

