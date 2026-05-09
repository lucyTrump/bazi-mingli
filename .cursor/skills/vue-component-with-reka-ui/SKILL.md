# Vue Component with Reka UI

**Description**: 使用 Vue 3 + Composition API + TypeScript + Tailwind CSS + Reka UI 创建高质量、可访问的组件。

**When to use**: 用户要求创建/修改任何 Vue 组件、UI 交互、表单、弹窗、数据展示等。

**Instructions**:
1. 始终使用 `<script setup lang="ts">` + Composition API。
2. 优先使用 Reka UI 的 primitives（如 AccordionRoot、Select、Dialog 等），保持无样式（headless），只加 Tailwind 类。
3. 类型严格：所有 props、emits、ref、computed 必须有完整 TypeScript 类型。
4. 样式：只用 Tailwind CSS 类，避免 scoped CSS，除非必要。
5. 确保组件完全可访问（accessibility），遵循 Reka UI 最佳实践。
6. 响应式优先，使用 ref/reactive/computed。
7. 组件名使用 PascalCase，文件名为 kebab-case。
8. 接口请求使用 `fetch`（可封装 `request`/`ApiRequestError`），不使用 axios。

**Notes**:
- Reka UI 是 headless 库，不要给它加默认样式。
- 保持组件小而专注，逻辑复杂时拆分。