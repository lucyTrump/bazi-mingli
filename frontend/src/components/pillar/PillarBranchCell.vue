<script setup lang="ts">
/**
 * 四柱「地支」大字格 + 格下神煞条（22px）：天乙、天德支取、空亡等。
 */
import { changShengChipClass } from "../../utils/baziDisplay";
import {
  shenShaBranchChipClass,
  shenShaTagShortLabel,
  shenShaTagTitle,
} from "../../utils/shenshaDisplay";
import YinYangWuXingRow from "./YinYangWuXingRow.vue";

defineProps<{
  branch: string;
  /** 以支本气藏干相对日干所论十神 */
  branchShiShenLabel: string;
  branchChangSheng: string;
  branchWx: string;
  branchYang: boolean | null;
  branchShenShaTags: string[];
}>();
</script>

<template>
  <div class="mx-auto flex w-full min-w-0 max-w-full flex-col items-stretch gap-px">
    <div
      class="box-border flex w-full min-w-0 max-w-full flex-col items-center gap-px rounded-lg border border-china-mist/90 bg-china-paper/95 px-0.5 py-0.5 shadow-guo-sm sm:px-0.5 md:py-3"
    >
      <div
        class="min-h-[1em] w-full max-w-full truncate px-px text-center text-xs font-bold leading-tight tracking-tight text-china-indigo md:text-sm"
        :title="branchShiShenLabel ? `地支十神：以支之五行、支之阴阳相对日干定正偏` : undefined"
      >
        {{ branchShiShenLabel || "\u00a0" }}
      </div>
      <div
        class="w-full"
        :class="
          branchChangSheng
            ? 'grid grid-cols-[minmax(0,1.75rem)_minmax(0,1fr)_minmax(0,1.75rem)] items-center gap-x-0.5'
            : 'flex justify-center'
        "
      >
        <div v-if="branchChangSheng" class="flex items-center justify-center self-center">
          <span :class="changShengChipClass()" :title="`日干在此支：${branchChangSheng}`">{{
            branchChangSheng
          }}</span>
        </div>
        <div class="flex min-w-0 flex-col items-center">
          <span
            class="font-brush text-4xl font-normal leading-none tracking-tight text-china-ink"
          >{{ branch || "—" }}</span>
          <YinYangWuXingRow
            v-if="branch && (branchWx || branchYang !== null)"
            variant="pillar"
            :yang="branchYang"
            :wuxing="branchWx"
          />
        </div>
        <div v-if="branchChangSheng" class="min-w-0 shrink-0" aria-hidden="true" />
      </div>
    </div>
    <div
      class="box-border flex h-[22px] min-h-[22px] max-h-[22px] w-full flex-nowrap items-center justify-center gap-px overflow-x-auto overflow-y-hidden px-px"
    >
      <span
        v-for="t in branchShenShaTags"
        :key="t"
        :class="shenShaBranchChipClass(t)"
        :title="shenShaTagTitle(t)"
      >{{ shenShaTagShortLabel(t) }}</span>
    </div>
  </div>
</template>
