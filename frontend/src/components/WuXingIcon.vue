<script setup lang="ts">
import { computed } from "vue";

/** 五行小图标（国风 Skill 五行色：木翠绿、火朱、土赭、金鎏、水靛） */
const props = withDefaults(
  defineProps<{
    wx: string;
    /** 藏干等小格用略小尺寸 */
    compact?: boolean;
  }>(),
  { compact: false },
);

const rings: Record<string, { fill: string; stroke: string; ink: string }> = {
  木: { fill: "#4A7043", stroke: "#2d4a2a", ink: "#f0f7ef" },
  火: { fill: "#C84B4B", stroke: "#8b2e2e", ink: "#fff8f6" },
  土: { fill: "#A67C52", stroke: "#6b4a32", ink: "#fdf6e9" },
  金: { fill: "#C9A227", stroke: "#7a5f15", ink: "#2a2208" },
  水: { fill: "#3D4F7C", stroke: "#283454", ink: "#eef3ff" },
};

const pal = computed(() => rings[props.wx] ?? null);
</script>

<template>
  <span
    class="inline-flex shrink-0 items-center justify-center"
    :class="compact ? 'h-[16px] w-[16px]' : 'h-[18px] w-[18px]'"
    aria-hidden="true"
  >
    <svg
      v-if="pal"
      viewBox="0 0 29 29"
      class="h-full w-full"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="14" cy="14" r="13" :fill="pal.fill" :stroke="pal.stroke" stroke-width="1" />
      <text
        x="14"
        y="14"
        text-anchor="middle"
        dominant-baseline="central"
        :fill="pal.ink"
        font-family="ui-sans-serif, system-ui, 'PingFang SC', 'Noto Serif SC', sans-serif"
        font-size="14"
        font-weight="700"
      >{{ wx }}</text>
    </svg>
  </span>
</template>
