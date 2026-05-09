<script setup lang="ts">
const props = withDefaults(
  defineProps<{
    items: Array<Record<string, unknown>> | undefined;
    /** 嵌入 Tab 等容器时不套外层 card、不显示标题 */
    embedded?: boolean;
  }>(),
  { embedded: false },
);

function asText(v: unknown): string {
  if (v === null || v === undefined) return "";
  return String(v);
}
</script>

<template>
  <component :is="props.embedded ? 'div' : 'section'" :class="props.embedded ? 'min-h-0' : 'card'">
    <h3 v-if="!props.embedded" class="mb-2 text-lg">当前大运十年逐年分析</h3>
    <div v-if="!props.items || props.items.length === 0" class="text-china-indigo/70">
      暂无数据
    </div>
    <div v-else class="grid gap-2.5">
      <article
        v-for="(it, i) in props.items"
        :key="i"
        class="rounded-xl border border-china-mist bg-china-paper/90 p-2.5 shadow-guo-sm"
      >
        <header class="flex flex-wrap gap-2.5 text-china-ink">
          <strong>{{ asText(it["公历年"]) }}年</strong>
          <span>虚岁{{ asText(it["虚岁"]) }}</span>
          <span>流年 {{ asText(it["流年"]) }}</span>
          <span class="rounded-sm bg-china-mist/50 px-2 py-0.5 text-sm text-china-indigo">{{ asText(it["吉凶标签"]) }}</span>
        </header>
        <p class="mt-2 mb-0 text-china-indigo">{{ asText(it["逐年简述"]) }}</p>
      </article>
    </div>
  </component>
</template>
