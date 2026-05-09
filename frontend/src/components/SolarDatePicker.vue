<script setup lang="ts">
import type { CalendarDate } from "@internationalized/date";
import { getLocalTimeZone, isEqualDay, parseDate, today } from "@internationalized/date";
import { computed, nextTick, ref, watch } from "vue";
import {
  CalendarCell,
  CalendarCellTrigger,
  CalendarGrid,
  CalendarGridBody,
  CalendarGridHead,
  CalendarGridRow,
  CalendarHeadCell,
  CalendarHeader,
  CalendarHeading,
  CalendarNext,
  CalendarPrev,
  CalendarRoot,
  PopoverContent,
  PopoverPortal,
  PopoverRoot,
  PopoverTrigger,
} from "reka-ui";

const props = defineProps<{
  modelValue: string;
}>();

const emit = defineEmits<{
  "update:modelValue": [value: string];
}>();

const MONTH_LABELS = [
  "一月",
  "二月",
  "三月",
  "四月",
  "五月",
  "六月",
  "七月",
  "八月",
  "九月",
  "十月",
  "十一月",
  "十二月",
] as const;

function safeParse(iso: string): CalendarDate {
  try {
    return parseDate(iso.slice(0, 10));
  } catch {
    return today(getLocalTimeZone());
  }
}

function daysInMonth(date: CalendarDate): number {
  return date.calendar.getDaysInMonth(date);
}

function clampDay(date: CalendarDate): CalendarDate {
  const max = daysInMonth(date);
  if (date.day <= max) return date;
  return date.set({ day: max });
}

const open = ref(false);
const panel = ref<"day" | "month" | "year">("day");
const yearBlockStart = ref(1990);

/** 与 Reka Calendar 同步的选中值 */
const calendarModel = ref(safeParse(props.modelValue));
const placeholderDate = ref(calendarModel.value);

/** 子面板改日时避免误关 Popover */
const suppressDayClose = ref(false);

function emitIfChanged(d: CalendarDate) {
  const s = d.toString();
  if (s !== props.modelValue) emit("update:modelValue", s);
}

watch(
  () => props.modelValue,
  (v) => {
    const next = safeParse(v);
    if (!isEqualDay(next, calendarModel.value)) {
      calendarModel.value = next;
      placeholderDate.value = next;
    }
  },
);

watch(calendarModel, (d, prev) => {
  emitIfChanged(d);
  if (
    open.value
    && panel.value === "day"
    && prev !== undefined
    && !suppressDayClose.value
    && !isEqualDay(d, prev)
  ) {
    open.value = false;
  }
});

watch(open, (isOpen) => {
  if (isOpen) {
    panel.value = "day";
    placeholderDate.value = calendarModel.value;
  }
});

const displayLabel = computed(() => {
  const d = calendarModel.value;
  return `${d.year}年${d.month}月${d.day}日`;
});

function openYearPicker() {
  const y = placeholderDate.value.year;
  yearBlockStart.value = Math.floor((y - 1) / 12) * 12 + 1;
  panel.value = "year";
}

function openMonthPicker() {
  panel.value = "month";
}

function shiftYearBlock(delta: number) {
  yearBlockStart.value += delta * 12;
}

function selectYear(y: number) {
  suppressDayClose.value = true;
  let next = calendarModel.value.set({ year: y });
  next = clampDay(next);
  calendarModel.value = next;
  placeholderDate.value = next;
  panel.value = "day";
  nextTick(() => {
    suppressDayClose.value = false;
  });
}

function selectMonth(m: number) {
  suppressDayClose.value = true;
  let base = calendarModel.value.set({ month: m, day: 1 });
  const max = daysInMonth(base);
  const day = Math.min(calendarModel.value.day, max);
  const next = base.set({ day });
  calendarModel.value = next;
  placeholderDate.value = next;
  panel.value = "day";
  nextTick(() => {
    suppressDayClose.value = false;
  });
}

function backToDay() {
  panel.value = "day";
}

const yearRange = () => {
  const start = yearBlockStart.value;
  return Array.from({ length: 12 }, (_, i) => start + i);
};

const cellTriggerClass =
  "flex size-8 items-center justify-center rounded-sm text-[13px] outline-none transition-colors " +
  "hover:bg-china-mist/50 focus-visible:ring-2 focus-visible:ring-china-vermilion focus-visible:ring-offset-1 " +
  "data-[disabled]:pointer-events-none data-[disabled]:opacity-35 " +
  "data-[outside-view]:text-china-indigo/40 " +
  "data-[selected]:bg-china-vermilion data-[selected]:font-bold data-[selected]:text-white " +
  "data-[today]:border data-[today]:border-china-vermilion/60";
</script>

<template>
  <PopoverRoot v-model:open="open">
    <PopoverTrigger
      type="button"
      class="w-full rounded-xl border border-china-mist bg-white/85 px-2.5 py-2 text-left text-[13px] text-china-ink shadow-guo-sm outline-none transition-all hover:border-china-vermilion/25 hover:bg-white hover:shadow-guo focus-visible:ring-2 focus-visible:ring-china-vermilion focus-visible:ring-offset-2 focus-visible:ring-offset-china-paper"
    >
      {{ displayLabel }}
    </PopoverTrigger>
    <PopoverPortal>
      <PopoverContent
        side="bottom"
        align="start"
        :side-offset="6"
        class="z-[220] w-[min(calc(100vw-2rem),20.5rem)] rounded-2xl border border-china-mist bg-china-paper/95 p-3 shadow-guo backdrop-blur-sm"
        @open-auto-focus.prevent
      >
        <div v-if="panel === 'year'" class="grid gap-2">
          <div class="flex items-center justify-between gap-2">
            <button
              type="button"
              class="rounded-sm border border-china-mist px-2 py-1 text-[13px] font-bold text-china-ink hover:bg-china-mist/40"
              @click="shiftYearBlock(-1)"
            >
              ‹
            </button>
            <span class="text-center text-[13px] font-bold text-china-indigo">
              {{ yearBlockStart }}年 — {{ yearBlockStart + 11 }}年
            </span>
            <button
              type="button"
              class="rounded-sm border border-china-mist px-2 py-1 text-[13px] font-bold text-china-ink hover:bg-china-mist/40"
              @click="shiftYearBlock(1)"
            >
              ›
            </button>
          </div>
          <div class="grid grid-cols-3 gap-1.5">
            <button
              v-for="y in yearRange()"
              :key="y"
              type="button"
              class="rounded-sm border py-2 text-[13px] font-bold transition-colors hover:bg-china-mist/40"
              :class="
                y === calendarModel.year
                  ? 'border-china-vermilion bg-china-vermilion/15 text-china-vermilion'
                  : 'border-china-mist text-china-ink'
              "
              @click="selectYear(y)"
            >
              {{ y }}
            </button>
          </div>
          <button
            type="button"
            class="w-full border border-china-mist py-1.5 text-[12px] text-china-indigo hover:bg-china-mist/30"
            @click="backToDay"
          >
            返回
          </button>
        </div>

        <div v-else-if="panel === 'month'" class="grid gap-2">
          <div class="text-center text-[13px] font-bold text-china-indigo">
            {{ placeholderDate.year }}年
          </div>
          <div class="grid grid-cols-3 gap-1.5">
            <button
              v-for="(label, idx) in MONTH_LABELS"
              :key="label"
              type="button"
              class="rounded-sm border py-2 text-[13px] font-bold transition-colors hover:bg-china-mist/40"
              :class="
                idx + 1 === calendarModel.month
                  ? 'border-china-vermilion bg-china-vermilion/15 text-china-vermilion'
                  : 'border-china-mist text-china-ink'
              "
              @click="selectMonth(idx + 1)"
            >
              {{ label }}
            </button>
          </div>
          <button
            type="button"
            class="w-full border border-china-mist py-1.5 text-[12px] text-china-indigo hover:bg-china-mist/30"
            @click="backToDay"
          >
            返回
          </button>
        </div>

        <CalendarRoot
          v-else
          v-model="calendarModel"
          v-model:placeholder="placeholderDate"
          locale="zh-CN"
          :week-starts-on="1"
          fixed-weeks
          class="w-full"
        >
          <template #default="{ grid, weekDays, date }">
            <CalendarHeader class="mb-2 flex items-center justify-between gap-1">
              <CalendarPrev
                class="flex size-8 shrink-0 items-center justify-center rounded-sm border border-china-mist text-china-ink hover:bg-china-mist/40"
              >
                ‹
              </CalendarPrev>
              <div class="flex min-w-0 flex-1 items-center justify-center gap-1">
                <button
                  type="button"
                  class="rounded-sm px-2 py-1 text-[13px] font-bold text-china-ink hover:bg-china-mist/40"
                  @click="openYearPicker"
                >
                  {{ date.year }}年
                </button>
                <button
                  type="button"
                  class="rounded-sm px-2 py-1 text-[13px] font-bold text-china-ink hover:bg-china-mist/40"
                  @click="openMonthPicker"
                >
                  {{ date.month }}月
                </button>
              </div>
              <CalendarNext
                class="flex size-8 shrink-0 items-center justify-center rounded-sm border border-china-mist text-china-ink hover:bg-china-mist/40"
              >
                ›
              </CalendarNext>
            </CalendarHeader>

            <div class="sr-only">
              <CalendarHeading />
            </div>

            <CalendarGrid
              v-for="month in grid"
              :key="month.value.toString()"
              class="w-full border-collapse"
            >
              <CalendarGridHead>
                <CalendarGridRow>
                  <CalendarHeadCell
                    v-for="day in weekDays"
                    :key="day"
                    class="w-8 pb-1 text-center text-[11px] font-medium text-china-indigo"
                  >
                    {{ day }}
                  </CalendarHeadCell>
                </CalendarGridRow>
              </CalendarGridHead>
              <CalendarGridBody>
                <CalendarGridRow
                  v-for="(weekRow, wi) in month.rows"
                  :key="wi"
                  class="w-full"
                >
                  <CalendarCell
                    v-for="cellDate in weekRow"
                    :key="cellDate.toString()"
                    :date="cellDate"
                    class="p-0 text-center"
                  >
                    <CalendarCellTrigger
                      :day="cellDate"
                      :month="month.value"
                      :class="cellTriggerClass"
                    />
                  </CalendarCell>
                </CalendarGridRow>
              </CalendarGridBody>
            </CalendarGrid>
          </template>
        </CalendarRoot>
      </PopoverContent>
    </PopoverPortal>
  </PopoverRoot>
</template>
