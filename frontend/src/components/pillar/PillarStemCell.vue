<script setup lang="ts">
/**
 * 四柱「天干」大字格：格上为天干侧神煞（天德干、月德干等）；格内为十神、坐支十二长生、阴阳五行。
 */
import { changShengChipClass } from "../../utils/baziDisplay";
import {
  shenShaBranchChipClass,
  shenShaTagShortLabel,
  shenShaTagTitle,
} from "../../utils/shenshaDisplay";
import YinYangWuXingRow from "./YinYangWuXingRow.vue";

withDefaults(
  defineProps<{
    stem: string;
    stemLabel: string;
    stemChangSheng: string;
    stemWx: string;
    stemYang: boolean | null;
    stemShenShaTags?: string[];
  }>(),
  { stemShenShaTags: () => [] },
);
</script>

<template>
  <div class="mx-auto flex w-full min-w-0 max-w-full flex-col items-stretch gap-px">
    <div
      class="box-border flex h-[22px] min-h-[22px] max-h-[22px] w-full flex-nowrap items-center justify-center gap-px overflow-x-auto overflow-y-hidden px-px"
    >
      <span
        v-for="t in stemShenShaTags"
        :key="t"
        :class="shenShaBranchChipClass(t)"
        :title="shenShaTagTitle(t)"
      >{{ shenShaTagShortLabel(t) }}</span>
    </div>
    <div
      class="mx-auto box-border flex w-full min-w-0 max-w-full flex-col items-center gap-px rounded-lg border border-china-mist/90 bg-china-paper/95 px-0.5 py-0.5 shadow-guo-sm sm:px-1 md:py-3"
    >
      <div
        class="min-h-[1em] w-full max-w-full truncate px-px text-center text-xs font-bold leading-tight tracking-tight text-china-indigo md:text-sm"
        :title="stemLabel || undefined"
      >
        {{ stemLabel || "\u00a0" }}
      </div>
      <div
        class="w-full"
        :class="
          stemChangSheng
            ? 'grid grid-cols-[minmax(0,1.75rem)_minmax(0,1fr)_minmax(0,1.75rem)] items-center gap-x-0.5'
            : 'flex justify-center'
        "
      >
        <div v-if="stemChangSheng" class="flex items-center justify-center self-center">
          <span :class="changShengChipClass()" :title="`天干坐支：${stemChangSheng}`">{{
            stemChangSheng
          }}</span>
        </div>
        <div class="flex min-w-0 flex-col items-center">
          <span
            class="font-brush text-4xl font-normal leading-none tracking-tight text-china-ink"
          >{{ stem || "—" }}</span>
          <YinYangWuXingRow
            v-if="stem && (stemWx || stemYang !== null)"
            variant="pillar"
            :yang="stemYang"
            :wuxing="stemWx"
          />
        </div>
        <div v-if="stemChangSheng" class="min-w-0 shrink-0" aria-hidden="true" />
      </div>
    </div>
  </div>
</template>
