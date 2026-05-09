<script setup lang="ts">
import { computed } from "vue";
import { RouterLink, useRoute } from "vue-router";

const route = useRoute();
const onReport = computed(() => route.name === "report");
</script>

<template>
  <header
    class="header-surface sticky top-0 z-50 border-b border-white/[0.07] shadow-[0_12px_40px_-12px_rgba(0,0,0,0.55)]"
    style="padding-top: max(0.5rem, env(safe-area-inset-top, 0px))"
  >
    <!-- 底纹与底部分割线 -->
    <div
      class="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_120%_80%_at_50%_-40%,rgba(200,75,75,0.12),transparent_55%)]"
      aria-hidden="true"
    />
    <div
      class="pointer-events-none absolute inset-0 opacity-[0.035] bg-[repeating-linear-gradient(125deg,transparent,transparent_4px,rgba(248,241,233,0.5)_4px,rgba(248,241,233,0.5)_5px)]"
      aria-hidden="true"
    />
    <div
      class="pointer-events-none absolute inset-x-0 bottom-0 h-px bg-gradient-to-r from-transparent via-china-vermilion/40 to-transparent"
      aria-hidden="true"
    />

    <div
      class="app-frame relative flex items-center justify-between gap-3 py-3 sm:gap-5 sm:py-3.5"
    >
      <RouterLink
        to="/"
        class="group flex min-w-0 flex-1 items-start gap-2.5 sm:items-center sm:gap-3"
      >
        <span
          class="mt-0.5 hidden h-9 w-1 shrink-0 rounded-full bg-gradient-to-b from-china-vermilion to-china-vermilion/50 shadow-[0_0_12px_rgba(200,75,75,0.35)] sm:mt-0 sm:block sm:h-10"
          aria-hidden="true"
        />
        <span class="flex min-w-0 flex-col gap-0.5 sm:flex-row sm:items-baseline sm:gap-2.5">
          <span
            class="font-seal text-lg leading-tight text-[#F3E9DC] transition duration-300 group-hover:text-china-paper sm:text-xl"
            style="letter-spacing: 0.14em"
          >遇事不决</span>
          <span
            class="text-[11px] font-medium leading-snug text-[#8FA89A] transition group-hover:text-[#A8C4B4] sm:max-w-[18rem] sm:text-xs md:max-w-none"
            >AI 演算 · 四柱与紫微斗数 · 研习参考</span>
        </span>
      </RouterLink>

      <nav
        class="flex shrink-0 items-center gap-1.5 sm:gap-2"
        aria-label="主导航"
      >
        <RouterLink
          to="/"
          class="rounded-full px-2.5 py-1.5 text-center text-xs font-bold text-white/70 transition duration-200 hover:bg-white/[0.08] hover:text-[#F3E9DC] sm:px-4 sm:text-sm"
          active-class="!bg-china-vermilion !text-white !shadow-[0_0_0_1px_rgba(255,255,255,0.12),0_4px_14px_-2px_rgba(200,75,75,0.45)]"
          title="进入四柱与紫微排盘"
        >
          <span class="sm:hidden">演算</span><span class="hidden sm:inline">排盘演算</span>
        </RouterLink>
        <span
          v-if="onReport"
          class="max-w-[5rem] truncate rounded-full bg-white/[0.06] px-2.5 py-1.5 text-center text-xs font-semibold text-[#E0D5C8] ring-1 ring-white/[0.1] sm:max-w-none sm:px-4 sm:text-sm"
          title="当前为推演报告阅览"
        ><span class="sm:hidden">报告</span><span class="hidden sm:inline">推演报告</span></span>
      </nav>
    </div>
  </header>
</template>

<style scoped>
.header-surface {
  background: linear-gradient(165deg, #1a2420 0%, #131a17 42%, #0e1412 100%);
}
</style>
