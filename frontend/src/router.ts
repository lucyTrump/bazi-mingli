import { createRouter, createWebHistory } from "vue-router";
import InputView from "./pages/InputView.vue";
import ReportView from "./pages/ReportView.vue";

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "input", component: InputView },
    { path: "/report/:reportId", name: "report", component: ReportView, props: true },
  ],
});
