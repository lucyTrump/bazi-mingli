<script setup lang="ts">
import { provide } from "vue";
import AppFooter from "./components/AppFooter.vue";
import AppHeader from "./components/AppHeader.vue";
import {
  createReportCreateBootstrap,
  reportCreateBootstrapKey,
} from "./providers/reportCreateBootstrap";

provide(reportCreateBootstrapKey, createReportCreateBootstrap());
</script>

<template>
  <div class="flex min-h-dvh w-full flex-col">
    <AppHeader />
    <main class="app-frame flex-1 py-4 sm:py-5">
      <router-view />
    </main>
    <AppFooter />
  </div>
</template>
