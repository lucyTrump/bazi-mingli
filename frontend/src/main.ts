import { createApp } from "vue";
import App from "./App.vue";
import { router } from "./router";
import "./styles.css";
import "@vuepic/vue-datepicker/dist/main.css";

createApp(App).use(router).mount("#app");

