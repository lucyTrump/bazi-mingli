<script setup lang="ts">
const year = new Date().getFullYear();
</script>

<template>
  <footer
    class="mt-auto border-t border-china-mist/75 bg-china-paper/40 backdrop-blur-[2px]"
    style="padding-bottom: max(0.75rem, env(safe-area-inset-bottom, 0px))"
  >
    <div class="app-frame py-4 sm:py-5">
      <p
        class="text-center text-[11px] leading-relaxed text-china-indigo/85 sm:text-xs md:text-sm"
      >
        本项目以
        <strong class="font-semibold text-china-indigo">人工智能辅助演算</strong>
        与
        <strong class="font-semibold text-china-indigo">结构化科学推演</strong>
        为主干，在传统四柱框架内呈现结果，并可在同一份报告中附带**紫微斗数命盘**（由前端 iztro 依生辰排盘，与四柱并列展示）；带有预测、吉凶倾向的表述
        <strong class="font-semibold text-china-indigo">仅</strong>
        供文化研习与思路参考，不构成医学、法律、投资等任何专业意见。请勿用于违法用途或高风险决策。
      </p>
      <p
        class="mt-3 text-center text-[10px] text-china-indigo/70 sm:text-[11px]"
      >
        © {{ year }} 四柱与紫微研习 · 版权所有
      </p>
      <p
        class="mt-1 text-center text-[10px] text-china-indigo/45 sm:text-[11px]"
      >
        AI 辅助演算 · 科学推演 · 研习预测
      </p>
    </div>
  </footer>
</template>
