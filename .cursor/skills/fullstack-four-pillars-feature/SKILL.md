# Fullstack Four Pillars Feature

**Description**: 完整实现四柱预测系统的某个功能模块（从需求到前后端对接）。

**When to use**: 用户说“实现XX功能”（如出生排盘页面、命理分析报告、运势查询等）。

**Instructions**:
1. **规划阶段**：确认需求 → 定义前后端数据接口 → 设计 UI 流程。
2. **后端**：实现计算逻辑 + API（用 Four Pillars Calculation 和 Python Backend API skill）。
3. **前端**：使用 Vue 3 + Reka UI + Tailwind 创建页面/组件，调用后端 API。
4. **数据流**：表单输入 → 前端校验 → 调用 API → 结构化展示结果（表格、图表、文字分析）。
5. **测试**：提供测试用例（不同出生时间）。
6. 最后优化用户体验和响应式布局。

**Notes**:
- 前端负责交互和美观，后端负责准确计算。
- 本项目在四柱之外附带 **紫微斗数**：由前端 `iztro` 排盘，经 `POST /api/report/create` 的 `ziwei` 字段持久化，报告页与 LLM 提示共用。
- 结果展示要清晰、专业，避免迷信色彩。