<script setup lang="ts">
/**
 * 阴阳徽 + 五行图标一行；四柱大字格与藏干格共用。
 */
import WuXingIcon from "../WuXingIcon.vue";

withDefaults(
  defineProps<{
    /** 阳=true 阴=false；null 不显示阴阳 */
    yang: boolean | null;
    /** 五行名，空则不显示图标 */
    wuxing: string;
    /** pillar：四柱天干/地支下；zang：藏干小格 */
    variant?: "pillar" | "zang";
  }>(),
  { variant: "pillar" },
);
</script>

<template>
  <div
    v-if="yang !== null || !!wuxing"
    class="flex items-center justify-center gap-px leading-none"
    :class="variant === 'zang' ? 'min-w-0 md:w-full' : ''"
  >
    <span
      v-if="yang !== null"
      class="rounded-full border font-bold leading-none p-0.5 text-[9px] md:text-[10px]"
      :class="[
        yang
          ? 'border-black/80 bg-white text-black'
          : 'border-black bg-black text-white',
      ]"
    >{{ yang ? "阳" : "阴" }}</span>
    <WuXingIcon v-if="wuxing" :wx="wuxing" :compact="variant === 'zang'" />
  </div>
</template>
