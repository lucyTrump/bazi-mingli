<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";

export interface KLinePoint {
  age: number;
  year: number;
  daYun: string;
  ganZhi: string;
  open: number;
  close: number;
  high: number;
  low: number;
  score: number;
  reason: string;
}

const props = defineProps<{
  points: KLinePoint[];
}>();

const canvasRef = ref<HTMLCanvasElement | null>(null);
const hoveredIdx = ref<number | null>(null);
const tipText = ref("将鼠标移至K线查看流年详批");
const activeDaYun = ref("");

const dayunOrder = computed(() => {
  const out: string[] = [];
  for (const p of props.points) {
    if (!out.includes(p.daYun)) out.push(p.daYun);
  }
  return out;
});

const dayunColors = computed(() => {
  const preset = [
    "#888780",
    "#534AB7",
    "#1D9E75",
    "#0F6E56",
    "#D85A30",
    "#BA7517",
    "#378ADD",
    "#185FA5",
    "#A32D2D",
    "#5F5E5A",
    "#9467BD",
    "#17A2B8",
  ];
  const m: Record<string, string> = {};
  dayunOrder.value.forEach((x, i) => {
    m[x] = preset[i % preset.length];
  });
  return m;
});

function toDataTuple(p: KLinePoint): [number, number, string, string, number, number, number, number, number, string] {
  return [p.age, p.year, p.daYun, p.ganZhi, p.open, p.close, p.high, p.low, p.score, p.reason];
}

const data = computed(() => props.points.map(toDataTuple));

function draw() {
  const canvas = canvasRef.value;
  if (!canvas) return;
  const parent = canvas.parentElement;
  if (!parent) return;
  const tuple = data.value;
  const w = parent.clientWidth || 800;
  const h = 420;
  const dpr = window.devicePixelRatio || 1;

  if (canvas.width !== w * dpr) {
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    canvas.style.width = `${w}px`;
    canvas.style.height = `${h}px`;
  }
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);

  if (tuple.length === 0) return;

  const pad = { l: 32, r: 8, t: 12, b: 52 };
  const cw = w - pad.l - pad.r;
  const ch = h - pad.t - pad.b;
  const n = tuple.length;
  const barW = Math.max(2, (cw / n) * 0.55);
  const gap = cw / n;
  const allVals = tuple.flatMap((x) => [x[6], x[7]]);
  const minV = Math.min(...allVals) - 3;
  const maxV = Math.max(...allVals) + 3;
  const toY = (v: number) => pad.t + ch * (1 - (v - minV) / (maxV - minV));

  const isDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  const gridC = isDark ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.05)";
  const textC = isDark ? "#666" : "#aaa";

  for (let g = 0; g <= 4; g += 1) {
    const y = pad.t + (ch * g) / 4;
    const v = Math.round(maxV - ((maxV - minV) * g) / 4);
    ctx.strokeStyle = gridC;
    ctx.lineWidth = 0.5;
    ctx.beginPath();
    ctx.moveTo(pad.l, y);
    ctx.lineTo(w - pad.r, y);
    ctx.stroke();
    ctx.fillStyle = textC;
    ctx.font = "9px sans-serif";
    ctx.textAlign = "right";
    ctx.fillText(String(v), pad.l - 3, y + 3);
  }

  let lastDY: string | null = null;
  tuple.forEach((d, i) => {
    const [age, year, dy, _gz, open, close, high, low] = d;
    const x = pad.l + (i + 0.5) * gap;
    const isBull = close >= open;
    const bull = "#1D9E75";
    const bear = "#E24B4A";
    const dyColor = dayunColors.value[dy] || "#888";

    if (dy !== lastDY && dy !== "童限") {
      ctx.strokeStyle = isDark ? "rgba(255,255,255,0.12)" : "rgba(0,0,0,0.08)";
      ctx.lineWidth = 0.5;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(x - gap / 2, pad.t);
      ctx.lineTo(x - gap / 2, h - pad.b + 8);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = dyColor;
      ctx.font = "9px sans-serif";
      ctx.textAlign = "left";
      ctx.fillText(dy, x - gap / 2 + 2, pad.t + 9);
      lastDY = dy;
    }

    ctx.strokeStyle = dyColor;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(x, toY(high));
    ctx.lineTo(x, toY(low));
    ctx.stroke();

    const bodyTop = Math.min(toY(open), toY(close));
    const bodyH = Math.max(Math.abs(toY(close) - toY(open)), 1.5);
    ctx.fillStyle = isBull ? bull : bear;
    if (hoveredIdx.value === i) {
      ctx.fillStyle = isBull ? "#5DCAA5" : "#F09595";
    }
    ctx.fillRect(x - barW / 2, bodyTop, barW, bodyH);

    if (age % 10 === 0 || age === 1) {
      ctx.fillStyle = textC;
      ctx.font = "9px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(`${age}岁`, x, h - pad.b + 13);
      ctx.fillText(String(year), x, h - pad.b + 24);
    }
  });

  if (hoveredIdx.value !== null && hoveredIdx.value >= 0 && hoveredIdx.value < tuple.length) {
    const x = pad.l + (hoveredIdx.value + 0.5) * gap;
    ctx.strokeStyle = isDark ? "rgba(255,255,255,0.2)" : "rgba(0,0,0,0.12)";
    ctx.lineWidth = 0.5;
    ctx.setLineDash([2, 2]);
    ctx.beginPath();
    ctx.moveTo(x, pad.t);
    ctx.lineTo(x, h - pad.b);
    ctx.stroke();
    ctx.setLineDash([]);
  }
}

function getIdx(e: MouseEvent | TouchEvent): number {
  const canvas = canvasRef.value;
  if (!canvas) return -1;
  const rect = canvas.getBoundingClientRect();
  const clientX = "touches" in e ? (e.touches[0]?.clientX ?? -1) : e.clientX;
  const mx = clientX - rect.left;
  const w = canvas.parentElement?.clientWidth || 0;
  const pad = { l: 32, r: 8 };
  const cw = w - pad.l - pad.r;
  const gap = cw / Math.max(1, data.value.length);
  return Math.floor((mx - pad.l) / gap);
}

function updateTipByHover() {
  if (hoveredIdx.value === null || hoveredIdx.value < 0 || hoveredIdx.value >= data.value.length) {
    tipText.value = "将鼠标移至K线查看流年详批";
    activeDaYun.value = "";
    return;
  }
  const d = data.value[hoveredIdx.value];
  const isBull = d[5] >= d[4];
  const dir = isBull ? "▲" : "▼";
  const color = isBull ? "#1D9E75" : "#E24B4A";
  tipText.value =
    `${dir} ${d[0]}岁（${d[1]}年） 大运：${d[2]} 流年：${d[3]} ` +
    `开 ${d[4]} 收 ${d[5]} 高 ${d[6]} 低 ${d[7]} 评分：${d[8]} ｜ ${d[9]}`;
  activeDaYun.value = d[2];
  const tip = document.getElementById("kline-tip");
  if (tip) tip.style.color = color;
}

function onMouseMove(e: MouseEvent) {
  const idx = getIdx(e);
  hoveredIdx.value = idx >= 0 && idx < data.value.length ? idx : null;
  updateTipByHover();
  draw();
}

function onMouseLeave() {
  hoveredIdx.value = null;
  updateTipByHover();
  draw();
}

function onResize() {
  const c = canvasRef.value;
  if (c) c.width = 0;
  draw();
}

watch(data, () => {
  hoveredIdx.value = null;
  updateTipByHover();
  draw();
});

onMounted(() => {
  draw();
  window.addEventListener("resize", onResize);
});

onBeforeUnmount(() => {
  window.removeEventListener("resize", onResize);
});
</script>

<template>
  <div class="grid gap-2">
    <div class="flex flex-wrap gap-4 text-[11px] text-china-indigo">
      <span class="flex items-center gap-1"><i class="inline-block h-2.5 w-2.5 rounded-sm bg-[#1D9E75]" />阳线（收&gt;开）</span>
      <span class="flex items-center gap-1"><i class="inline-block h-2.5 w-2.5 rounded-sm bg-[#E24B4A]" />阴线（收&lt;开）</span>
      <span class="flex items-center gap-1"><i class="inline-block h-3 w-[2px] bg-[#378ADD]" />影线</span>
    </div>
    <div class="relative h-[420px] w-full">
      <canvas ref="canvasRef" @mousemove="onMouseMove" @mouseleave="onMouseLeave" />
    </div>
    <div id="kline-tip" class="min-h-9 text-xs text-china-indigo">
      {{ tipText }}
    </div>
    <div class="flex flex-wrap gap-1.5">
      <span
        v-for="dy in dayunOrder"
        :key="dy"
        class="rounded border border-china-mist bg-china-paper/80 px-2 py-0.5 text-[11px] text-china-indigo"
        :class="{ '!bg-china-amber/20 !text-china-ink': activeDaYun === dy }"
        :style="{ borderLeft: `3px solid ${dayunColors[dy] || '#888'}` }"
      >{{ dy }}</span>
    </div>
  </div>
</template>

