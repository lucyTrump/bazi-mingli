<script setup lang="ts">
const props = withDefaults(
  defineProps<{ text: string; embedded?: boolean }>(),
  { embedded: false },
);
</script>

<template>
  <component :is="props.embedded ? 'div' : 'section'" :class="props.embedded ? 'min-h-0' : 'card'">
    <h3 v-if="!props.embedded" class="mb-2 text-lg">完整报告（文本）</h3>
    <pre
      class="m-0 max-h-[55vh] overflow-y-auto whitespace-pre-wrap break-words rounded-xl border border-china-mist bg-china-paper/90 p-3 font-traditional text-china-ink shadow-guo-sm leading-[1.9] tracking-loosecn"
    >{{ props.text }}</pre>
  </component>
</template>
