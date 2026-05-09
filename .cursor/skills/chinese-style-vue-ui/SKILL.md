# Chinese Style Vue UI

**Description**: 使用 Vue 3 + Composition API + TypeScript + Tailwind CSS + Reka UI，创建具有浓郁中国风（国风/中式古典韵味）的现代网页界面。特别适用于**四柱与紫微斗数**排盘、命理分析报告、结果展示等，让设计既有传统文化美感，又专业、优雅、响应式。

**When to use**: 
- 用户要求“做中国风页面”“国风设计”“中式风格界面”“有古典韵味的UI”
- 创建首页、排盘结果页、分析报告、表单、卡片、仪表盘等任何视觉界面时
- 需要提升页面文化氛围和高级感时

**Instructions**:
1. **核心美学原则**（必须严格遵循）：
	- 配色：以低饱和复古色为主 — 墨黑 (#1A1A1A)、米白/宣纸白 (#F8F1E9)、朱砂红 (#C84B4B)、宋代青绿 (#5C7A6F)、鎏金/杏黄 (#E8B923)、水墨灰 (#666666)。主背景常用米白或深墨，强调留白。
	- 字体：标题使用仿宋、楷体或优雅的无衬线中文字体（推荐系统字体栈：`"Noto Serif SC", "Songti SC", system-ui`）。正文用思源宋体或系统默认。重要标题可加轻微书法笔触感（通过字体粗细或阴影）。
	- 布局：对称或留白极简，参考中国画构图（疏密有致）。常用竖排标题、卷轴式卡片、折扇/屏风式分隔。优先使用 Reka UI 的 primitives（如 Card、Accordion、Dialog、Tabs）并用 Tailwind 重塑中式外观。
	- 装饰元素：轻量使用祥云纹、回纹、水墨边框、古建窗格、印章效果（可用 CSS border-image 或 background-image）。避免廉价的过度装饰，追求“雅致”而非“堆砌”。

2. **组件开发规范**：
	- 始终使用 `<script setup lang="ts">` + Composition API，类型完整。
	- 优先使用 Reka UI 无头组件，只添加 Tailwind 类来实现中国风样式（不要覆盖 Reka 默认样式太多）。
	- 卡片/容器：圆角适中（rounded 或 rounded-xl），添加轻微内阴影（shadow-sm 或 shadow-md），边框用细线或水墨纹（border border-[#D4C3A8]）。
	- 按钮：采用“锦缎”或“印章”感 — 背景用朱砂红/鎏金，hover 时轻微抬升 + 墨迹扩散效果（用 transition 和 scale）。
	- 排盘结果展示：用表格或网格，颜色区分五行（木：翠绿 #4A7043，火：朱红，水：靛蓝，金：鎏金，土：赭黄）。大运/流年用类似卷轴的横向滚动或 Accordion 折叠。
	- 动画：轻柔优雅（fade、slide），避免现代科技感动画。可用 Tailwind transition + 少量 CSS @keyframes 模拟墨迹晕染或纸张展开。

3. **Tailwind 使用技巧**（扩展项目 tailwind.config.js 后推荐）：
   - 自定义颜色：
    ```js
    theme: {
			extend: {
					colors: {
					'ink': '#1A1A1A',
					'ricepaper': '#F8F1E9',
					'vermilion': '#C84B4B',
					'song-green': '#5C7A6F',
					'gilt': '#E8B923',
					}
			}
    }
    ```
  - 常用类示例：
		- 背景：`bg-ricepaper dark:bg-ink`
		- 卡片：`bg-white/80 backdrop-blur-md border border-[#D4C3A8] shadow-md rounded`
		- 标题：`font-serif text-4xl tracking-wider text-ink border-b border-dotted border-vermilion/30`
		- 按钮：`bg-vermilion hover:bg-vermilion/90 text-white font-medium px-8 py-3 rounded-2xl transition-all active:scale-95`

4. **四柱与紫微展示的设计建议**：
	- 排盘核心区域像“命盘卷轴”或“八卦图”布局；**紫微十二宫**可用环形方位 + 中宫，或分格签条，与四柱卡片区风格统一。
	- 结果分析分模块用中式标签或印章式标题（性格、事业、婚姻等）。
	- 添加轻微粒子效果（如飘落的花瓣或云雾）或静态水墨背景图（性能友好）。
	- 移动端：保持竖排阅读友好，像传统书页。

**Templates**（直接复制使用）：
- **中式卡片模板**：
```vue
    <div class="bg-ricepaper border border-[#D4C3A8] rounded-3xl shadow-sm p-8 relative overflow-hidden">
    <div class="absolute top-4 right-4 text-xs text-vermilion font-serif">印</div>
    <h2 class="font-serif text-3xl text-ink mb-6 border-b pb-2">八字排盘</h2>
    <!-- 内容 -->
</div>