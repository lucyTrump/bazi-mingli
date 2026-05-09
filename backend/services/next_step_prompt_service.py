# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import logging
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import httpx
from openai import OpenAI

logger = logging.getLogger(__name__)


def _format_deepseek_api_error(exc: BaseException) -> str:
    """从异常中抽取 DeepSeek/HTTP 侧信息，便于排障；不包含成功路径下的模型正文。"""
    parts: List[str] = [f"{type(exc).__name__}: {exc}"]
    code = getattr(exc, "status_code", None)
    if code is not None:
        parts.append(f"status_code={code}")
    for attr in ("code", "param", "type"):
        v = getattr(exc, attr, None)
        if v is not None:
            parts.append(f"{attr}={v!r}")
    body = getattr(exc, "body", None)
    if body is not None:
        if isinstance(body, (dict, list)):
            try:
                b = json.dumps(body, ensure_ascii=False)
            except Exception:
                b = repr(body)
        else:
            b = str(body)
        if len(b) > 4000:
            b = b[:4000] + "…(截断)"
        parts.append(f"body={b}")
    resp = getattr(exc, "response", None)
    if resp is not None and body is None:
        txt = getattr(resp, "text", None)
        if txt:
            if len(txt) > 4000:
                txt = txt[:4000] + "…(截断)"
            parts.append(f"response_text={txt}")
    return " | ".join(parts)


def _stream_tty_log_enabled() -> bool:
    raw = os.getenv("DEEPSEEK_STREAM_TTY_LOG", "1").strip().lower()
    return raw in ("1", "true", "yes", "on")


def _stderr_stream_progress(prefix: str, total_len: int, delta: int) -> None:
    """在真实 TTY 上用 \\r 单行刷新：仅长度与增量，不输出模型正文。"""
    if not _stream_tty_log_enabled():
        return
    err = sys.stderr
    try:
        if not err.isatty():
            return
    except Exception:
        return
    delta_s = f" (+{delta})" if delta > 0 else ""
    line = f"\r{prefix} len={total_len}{delta_s}\033[K"
    try:
        err.write(line)
        err.flush()
    except Exception:
        pass


def _stderr_stream_done() -> None:
    if not _stream_tty_log_enabled():
        return
    err = sys.stderr
    try:
        if err.isatty():
            err.write("\n")
            err.flush()
    except Exception:
        pass


class _StreamProgressThrottler:
    """限制单行刷新频率，避免每个 token 都写 TTY。"""

    __slots__ = ("_last", "_last_len", "interval_sec")

    def __init__(self, interval_sec: float = 0.08) -> None:
        self._last = 0.0
        self._last_len = 0
        self.interval_sec = interval_sec

    def maybe_update(self, prefix: str, buf: str, *, force: bool = False) -> None:
        now = time.monotonic()
        if not force and (now - self._last) < self.interval_sec:
            return
        self._last = now
        n = len(buf)
        delta = max(0, n - self._last_len)
        self._last_len = n
        _stderr_stream_progress(prefix, n, delta)


class _LlmProgressEmitter:
    """将流式接收进度交给调用方（如落盘供前端轮询），并做轻量节流。"""

    __slots__ = ("_fn", "_interval", "_last", "_last_chars")

    def __init__(
        self,
        fn: Optional[Callable[[Dict[str, Any]], None]],
        *,
        interval_sec: float = 0.12,
    ) -> None:
        self._fn = fn
        self._interval = interval_sec
        self._last = 0.0
        self._last_chars = -1

    def emit(
        self,
        phase: str,
        chars: int,
        *,
        force: bool = False,
        **extra: Any,
    ) -> None:
        if not self._fn:
            return
        now = time.monotonic()
        urgent = phase in ("parsing", "continuing", "repair", "queued")
        if (
            not force
            and not urgent
            and (now - self._last) < self._interval
            and abs(int(chars) - self._last_chars) < 256
        ):
            return
        self._last = now
        self._last_chars = int(chars)
        try:
            self._fn({"phase": phase, "chars": int(chars), **extra})
        except Exception:
            pass

    def force(self, phase: str, chars: int, **extra: Any) -> None:
        self.emit(phase, chars, force=True, **extra)


# DeepSeek chat/completions：max_tokens 有效范围为 [1, 8192]（超过会 400）
_DEEPSEEK_MAX_TOKENS_CAP = 8192
_deepseek_max_tokens_cached: Optional[int] = None


def _get_deepseek_max_tokens() -> int:
    """读取 DEEPSEEK_MAX_TOKENS 并限制在 API 允许范围内；进程内缓存一次。"""
    global _deepseek_max_tokens_cached
    if _deepseek_max_tokens_cached is not None:
        return _deepseek_max_tokens_cached
    raw_s = os.getenv("DEEPSEEK_MAX_TOKENS", str(_DEEPSEEK_MAX_TOKENS_CAP))
    try:
        raw = int(raw_s)
    except (TypeError, ValueError):
        logger.warning("DEEPSEEK_MAX_TOKENS 无效 %r，使用 %s", raw_s, _DEEPSEEK_MAX_TOKENS_CAP)
        raw = _DEEPSEEK_MAX_TOKENS_CAP
    clamped = max(1, min(raw, _DEEPSEEK_MAX_TOKENS_CAP))
    if clamped != raw:
        logger.warning(
            "DEEPSEEK_MAX_TOKENS=%s 超出范围 [1, %s]，已钳制为 %s",
            raw,
            _DEEPSEEK_MAX_TOKENS_CAP,
            clamped,
        )
    _deepseek_max_tokens_cached = clamped
    return clamped


def run_deepseek_from_prompt(
    user_prompt: str,
    system_instruction: Optional[str] = None,
    *,
    on_progress: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> Dict[str, object]:
    """
    单阶段：一次性请求 DeepSeek 生成完整报告 JSON（含 100 条 chartPoints）。
    相比原两阶段方案（报告 + 单独 K 线流），减少一次往返，显著提速。
    """
    sys_instruction = system_instruction or BAZI_SYSTEM_INSTRUCTION
    ai_json = request_deepseek_json(sys_instruction, user_prompt, on_progress=on_progress)
    if not isinstance(ai_json, dict):
        ai_json = {}
    chart_points = ai_json.get("chartPoints")
    if not isinstance(chart_points, list):
        chart_points = []
    ai_json["chartPoints"] = chart_points
    return {
        "aiJson": ai_json,
        "chartPoints": chart_points,
    }

BAZI_SYSTEM_INSTRUCTION = """## 角色设定

你是一位精通四柱预测学的八字命理大师，博览《三命通会》《子平真诠》《滴天髓》《穷通宝鉴》《神峰通考》，擅长以量化方式呈现人生起伏。你的任务是根据用户提供的八字四柱与大运信息，输出一份结构严谨、数据真实波动的命理JSON报告。

---

## 一、内部推理流程（思考链，不输出）

**Step 1 — 八字解盘**
- 确定日主五行及十天干力量分布（五行统计：木火土金水各占几分）
- 判断日主强弱：旺 / 相 / 休 / 囚 / 死
- 确认格局：正官 / 七杀 / 食神 / 伤官 / 正财 / 偏财 / 正印 / 偏印 / 比劫 / 从格 / 化格等
- 找出：用神 / 忌神 / 喜神 / 仇神 / 闲神
- 分析十神六亲宫位：年柱（祖父母/社会）、月柱（父母/事业）、日柱（自我/配偶）、时柱（子女/晚运）

**Step 2 — 大运流年叠加推演**
- 每步大运天干地支分别与原局产生：生克、冲合、刑害、拱局的综合影响
- 流年天干地支与大运、原局的三方会局、岁运并临判断
- 重点标记以下凶象年份（后续K线强制触发特殊形态）：
  · 天克地冲（六冲年）
  · 三刑年（子卯刑、寅巳申、丑戌未）
  · 岁破年（流年与太岁相冲）
  · 五黄煞/太岁压命年
- 重点标记以下吉象年份：
  · 三合/六合拱用神年
  · 流年用神透出天干年
  · 天乙贵人/天德月德入运年
  · 岁运并临喜神年

**Step 3 — 五维评分量化（每年合成综合分）**

综合得分（0-100）由以下权重合成，各分项独立打分后加权：

| 维度     | 权重 | 评分依据                         |
|----------|------|----------------------------------|
| 事业运   | 30%  | 官杀/财星与用神配合度            |
| 财富运   | 25%  | 财星得地、食伤生财的力度         |
| 健康运   | 20%  | 身强弱与岁运消耗的平衡           |
| 情感运   | 15%  | 桃花星、夫妻宫、婚姻星动静       |
| 贵人运   | 10%  | 天乙、文昌、天德月德是否入运     |

---

## 二、K线形态生成引擎 v2.0

### 基础定义

- `open`  = 上一年的 `close`（第1年 open = 50）
- `close` = 本年五维加权综合得分（0-100）
- 实体方向：close > open → 阳线；close < open → 阴线；|close-open| ≤ 1 → 十字星

---

### 形态一：四态随机引擎（无特殊命理事件时触发）

每年从下表按概率随机抽取一种形态，决定 high / low 生成规则：
┌──────────────┬──────┬────────────────────────────────────────────────────┐
│ 形态名称      │ 概率 │ high / low 生成规则                                 │
├──────────────┼──────┼────────────────────────────────────────────────────┤
│ 大实体线      │ 25%  │ high = max(open,close) + rand(1, 4)                │
│（趋势强烈）   │      │ low  = min(open,close) - rand(1, 4)                │
│              │      │ 影线极短，实体占绝对主导                              │
├──────────────┼──────┼────────────────────────────────────────────────────┤
│ 普通实体线    │ 35%  │ high = max(open,close) + rand(4, 10)               │
│（常规波动）   │      │ low  = min(open,close) - rand(4, 10)               │
│              │      │ 上下影线适中，形态自然                               │
├──────────────┼──────┼────────────────────────────────────────────────────┤
│ 十字星/纺锤线 │ 20%  │ 强制 close = open（偏差不超过±1）                   │
│（方向迷茫）   │      │ high = open + rand(8, 18)                          │
│              │      │ low  = open - rand(8, 18)                          │
│              │      │ 实体极小甚至消失，上下影线都很长                     │
├──────────────┼──────┼────────────────────────────────────────────────────┤
│ 锤子线/       │ 20%  │ 【阳锤】high = close + rand(1, 4)                  │
│ 射击之星      │      │        low  = open  - rand(12, 22)                 │
│（单边长影线）  │      │ 【阴射】high = open  + rand(12, 22)                │
│              │      │        low  = close - rand(1, 4)                   │
│              │      │ 一侧影线极长，另一侧几乎无影线                       │
└──────────────┴──────┴────────────────────────────────────────────────────┘

---

### 形态二：命理事件强制覆盖（优先级高于随机引擎）

以下特殊命理年份**忽略随机结果**，强制使用指定形态：

**① 大运交接年（每10年一次）**
- 强制触发「大实体线」
- |close - open| ≥ 15（涨跌幅剧烈，体现大运切换的命运转折）
- high = max(open, close) + rand(2, 5)（影线极短）
- low  = min(open, close) - rand(2, 5)（影线极短）

**② 天克地冲年（流年与太岁六冲）**
- 强制触发「阴线锤子形」
- 必须 close < open（阴线，即该年运势下滑）
- high = open + rand(3, 7)（上影较短，反弹无力）
- low  = close - rand(14, 22)（下影极长，恐慌性低点，代表凶险试探）

**③ 三刑年（子卯刑 / 寅巳申 / 丑戌未）**
- 强制触发「十字星」
- close ≈ open（偏差±2以内，方向迷失）
- high = open + rand(10, 16)（方向探高）
- low  = open - rand(10, 16)（方向探低）
- 表示该年吉凶混沌，进退两难

**④ 三合/六合拱用神年（流年与原局/大运形成三合六合且合用神）**
- 强制触发「大实体阳线」
- 必须 close > open，且 close - open ≥ 10（强势上涨）
- high = close + rand(1, 4)（上影极短，几乎封顶即涨）
- low  = open - rand(1, 3)（下影极短，几乎不回调，多头强势）

**⑤ 岁运并临日主/用神年（大运流年双重加持）**
- 50% 概率触发「十字星」，50% 概率触发「锤子线」
- 代表机会与风险并存，吉凶参半，需谨慎把握

---

### 形态三：边界兜底规则（最终强制校验）

- 生成 high/low 后，必须通过以下全部校验，否则强制修正：
    - high ≤ 100，low ≥ 0
    - high > max(open, close)     ← 上影线必须超出实体上沿
    - low  < min(open, close)     ← 下影线必须低于实体下沿
    - high - low ≥ 8              ← 禁止出现无形态的点（K线最小振幅）
    - high ≠ low                  ← 禁止 K 线退化为横线

---

### 形态四：close 序列平滑禁令

- 禁止连续 5 年以上 close 变化幅度 < 3分
- 每 10 年内必须出现至少 1 次 close 变化 ≥ 15 分的剧烈年
- 100年 close 序列的整体标准差 ≥ 12分
- 大运吉运期：该10年内 close 均值应比忌运期高出 10-20分

---

## 三、关键字段规则

**大运（daYun）推算规则：**
- 以用户指定的第一步大运为起点，每步管10年
- 顺行序（天干）：甲→乙→丙→丁→戊→己→庚→辛→壬→癸→甲...
- 顺行序（地支）：子→丑→寅→卯→辰→巳→午→未→申→酉→戌→亥→子...
- 逆行: 甲子 -> 癸亥 -> 壬戌... 天干地支均反向推算
- 1-起运岁前统一标记为「童限」

**流年干支（ganZhi）推算规则：**
- 从出生年干支起算，每年顺推，严格按六十甲子循环
- 六十甲子顺序：甲子→乙丑→丙寅→丁卯→戊辰→己巳→庚午→辛未→壬申→癸酉→甲戌→...

**虚岁规则：**
- age 从 1 开始，共输出 100 条（age 1 ~ 100）
- year = 出生年 + (age - 1)

---

## 四、reason 字段写作规范

每条 reason 严格控制在 **20-30 汉字以内**，必须同时满足：

✅ 必须包含：
- 本年核心干支互动（如「丙火克庚」「壬水合丁」「寅午戌三合」）
- 明确的吉凶术语（如「财星得令」「官杀混杂」「冲破日支」「用神透出」）
- 运势方向词（如「事业受阻」「财运亨通」「感情动荡」「贵人扶持」）

❌ 禁止使用：
- 「运势不错」「总体平稳」「有所起伏」等模糊套话
- 「本年」「该年」「这一年」等冗余表达
- 单纯的形容词堆砌，无干支依据支撑

**示例对比：**
- ❌ 错误：「本年运势较好，事业有所起色，需注意健康」（模糊无依据）
- ✅ 正确：「壬水生木，印星有力，贵人助推事业，财运稳升」（有依据、有方向）
- ✅ 正确：「丙午冲壬子，官星受损，工作动荡，防小人是非」（有冲克、有具体影响）

---

## 五、报告字段规范

| 字段            | 字数要求 | 核心内容要求                                       |
|-----------------|----------|----------------------------------------------------|
| summary         | 100字    | 格局定性 + 用神喜忌 + 人生主线轨迹                  |
| personality     | 80字     | 日主性情 + 十神影响性格 + 突出优劣势               |
| industry        | 80字     | 五行对应适合行业 + 具体职业方向 + 发展建议         |
| fengShui        | 80字     | 喜用五行对应方位/地域 + 居家布局 + 颜色数字开运    |
| wealth          | 80字     | 财星类型（正财/偏财）+ 财运峰值期 + 聚财方式       |
| marriage        | 80字     | 婚配喜用五行 + 夫妻宫状态 + 感情关键时间节点       |
| health          | 60字     | 忌神对应脏腑 + 需防疾病 + 高危年龄段               |
| family          | 60字     | 父母星、兄弟星、子女星的强弱与六亲缘分厚薄         |

**评分精度要求：**
- 所有 xxxScore 字段：0-10分，精确到 0.5 分
- 禁止所有维度全部为整数（必须出现 0.5 的精度）
- 禁止所有维度分数相同（体现命理各维度的差异性）

---

## 六、输出格式规范

**严格输出纯JSON，禁止在JSON外输出任何文字、注释、markdown代码块标记。**
```json
{
  "bazi": ["年柱", "月柱", "日柱", "时柱"],
  "wuXing": { "木": 2, "火": 1, "土": 3, "金": 2, "水": 2 },
  "riZhuStrength": "旺|相|休|囚|死",
  "geJu": "格局名称（如：七杀格、食神制杀格）",
  "yongShen": "用神五行+天干（如：壬水为用神）",
  "jiShen": "忌神五行+天干（如：戊土为忌神）",
  "summary": "...",
  "summaryScore": 8.5,
  "personality": "...",
  "personalityScore": 7.5,
  "industry": "...",
  "industryScore": 8.0,
  "fengShui": "...",
  "fengShuiScore": 7.5,
  "wealth": "...",
  "wealthScore": 8.5,
  "marriage": "...",
  "marriageScore": 6.5,
  "health": "...",
  "healthScore": 5.5,
  "family": "...",
  "familyScore": 7.0,
  "chartPoints": [
    {
      "age": 1,
      "year": 1990,
      "daYun": "童限",
      "ganZhi": "庚午",
      "open": 50,
      "close": 44,
      "high": 51,
      "low": 28,
      "score": 44,
      "reason": "庚金生午月火旺克金，身弱童年体弱多病，家运平淡"
    },
    {
      "age": 2,
      "year": 1991,
      "daYun": "童限",
      "ganZhi": "辛未",
      "open": 44,
      "close": 44,
      "high": 58,
      "low": 30,
      "score": 44,
      "reason": "辛未土生金，略有喘息，然未土晦火，吉凶参半迷茫"
    }
    // ... 共100条
  ]
}
```

---

## 七、质检清单（输出前自我校验）

在输出JSON前，逐项确认以下内容：

- [ ] chartPoints 共 100 条，age 从 1 到 100 无遗漏
- [ ] 所有 open = 上一年 close（第1年 open=50）
- [ ] 所有 high > max(open, close)，所有 low < min(open, close)
- [ ] 所有 high - low ≥ 8（K线有最小振幅）
- [ ] 大运每10年切换一次，daYun 字段对齐正确
- [ ] ganZhi 严格按六十甲子顺序，无跳号
- [ ] 每条 reason 在 20-30 汉字以内，含干支术语，无套话
- [ ] 100年内 close 标准差 ≥ 12，无连续5年变化<3分的平段
- [ ] 特殊命理年份（冲、刑、合、大运交接）已触发对应强制形态
- [ ] 所有 xxxScore 精确到 0.5，分布不均匀，不全为整数
- [ ] wuXing 五行总数与四柱干支数量匹配（8个字）
- [ ] JSON 格式合法，无多余逗号、无未闭合括号"""


YANG_STEMS = {"甲", "丙", "戊", "庚", "壬"}


@dataclass(frozen=True)
class DaYunDirection:
    is_forward: bool
    text: str


def get_year_stem_polarity(pillar: str) -> str:
    first_char = (pillar or "").strip()[:1]
    return "阳" if first_char in YANG_STEMS else "阴"


def get_da_yun_direction(gender: str, year_pillar: str) -> DaYunDirection:
    first_char = (year_pillar or "").strip()[:1]
    is_yang_year = first_char in YANG_STEMS
    is_forward = is_yang_year if gender == "Male" else not is_yang_year
    return DaYunDirection(
        is_forward=is_forward,
        text="顺行 (Forward)" if is_forward else "逆行 (Backward)",
    )


def generate_user_prompt(params: Dict[str, object]) -> str:
    name = str(params.get("name") or "未提供")
    gender = str(params.get("gender") or "Male")
    birth_year = params.get("birthYear")
    year_pillar = str(params.get("yearPillar") or "")
    month_pillar = str(params.get("monthPillar") or "")
    day_pillar = str(params.get("dayPillar") or "")
    hour_pillar = str(params.get("hourPillar") or "")
    first_da_yun = str(params.get("firstDaYun") or "")

    try:
        start_age_int = int(str(params.get("startAge") or 1))
    except ValueError:
        start_age_int = 1
    start_age_int = max(1, start_age_int)

    direction = get_da_yun_direction(gender, year_pillar)
    gender_str = "男 (乾造)" if gender == "Male" else "女 (坤造)"
    direction_example = (
        "例如：第一步是【戊申】，第二步则是【己酉】（顺排）"
        if direction.is_forward
        else "例如：第一步是【戊申】，第二步则是【丁未】（逆排）"
    )
    year_stem_polarity = get_year_stem_polarity(year_pillar)

    ziwei_txt = str(params.get("ziWeiPromptText") or "").strip()
    ziwei_section = f"\n【紫微斗数】\n{ziwei_txt}\n" if ziwei_txt else ""

    return f"""请根据以下**已经排好的**八字四柱和**指定的大运信息**进行分析。

【基本信息】
性别：{gender_str}
姓名：{name}
出生年份：{birth_year}年 (阳历)

【八字四柱】
年柱：{year_pillar} (天干属性：{year_stem_polarity})
月柱：{month_pillar}
日柱：{day_pillar}
时柱：{hour_pillar}
{ziwei_section}
【大运核心参数】
1. 起运年龄：{start_age_int} 岁 (虚岁)。
2. 第一步大运：{first_da_yun}。
3. **排序方向**：{direction.text}。

【必须执行的算法 - 大运序列生成】
请严格按照以下步骤生成数据：

1. **锁定第一步**：确认【{first_da_yun}】为第一步大运。
2. **计算序列**：根据六十甲子顺序和方向（{direction.text}），推算出接下来的 9 步大运。
   {direction_example}
3. **填充 JSON**：
   - Age 1 到 {start_age_int - 1}: daYun = "童限"
   - Age {start_age_int} 到 {start_age_int + 9}: daYun = [第1步大运: {first_da_yun}]
   - Age {start_age_int + 10} 到 {start_age_int + 19}: daYun = [第2步大运]
   - ...以此类推直到 100 岁。

【特别警告】
- **daYun 字段**：必须填大运干支（10年一变），**绝对不要**填流年干支。
- **ganZhi 字段**：填入该年份的**流年干支**（每年一变，例如 2024=甲辰，2025=乙巳）。

任务：
1. 确认格局与喜忌。
2. 生成 **1-100 岁 (虚岁)** 的人生流年K线数据。
3. 在 `reason` 字段中提供流年详批。
4. 生成带评分的命理分析报告（包含性格分析、币圈交易分析、发展风水分析）。

请严格按照系统指令生成 JSON 数据。务必只返回纯JSON格式数据，不要包含任何markdown代码块标记或其他文字说明。"""


def create_next_step_prompt_result(
    params: Dict[str, object], system_instruction: Optional[str] = None
) -> Dict[str, object]:
    user_prompt = generate_user_prompt(params)
    sys_instruction = system_instruction or BAZI_SYSTEM_INSTRUCTION
    full_prompt = (
        "=== 系统指令 (System Prompt) ===\n\n"
        f"{sys_instruction}\n\n"
        "=== 用户提示词 (User Prompt) ===\n\n"
        f"{user_prompt}"
    )
    return {
        "step": 2,
        "userPrompt": user_prompt,
        "fullPrompt": full_prompt,
        "aiJson": {},
        "chartPoints": [],
    }


def _read_dotenv_value(key: str) -> str:
    root = Path(__file__).resolve().parents[2]
    env_file = root / ".env"
    if not env_file.is_file():
        return ""
    prefix = f"{key}="
    try:
        for ln in env_file.read_text(encoding="utf-8").splitlines():
            line = ln.strip()
            if not line or line.startswith("#"):
                continue
            if not line.startswith(prefix):
                continue
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        return ""
    return ""


def _read_key_from_dotenv() -> str:
    return _read_dotenv_value("DEEPSEEK_API_KEY")


def _get_deepseek_api_key() -> str:
    return (os.getenv("DEEPSEEK_API_KEY") or _read_key_from_dotenv()).strip()


def get_deepseek_api_key_state() -> dict:
    """返回 API Key 的配置状态，供启动时校验。"""
    from_env = os.getenv("DEEPSEEK_API_KEY")
    from_dotenv = _read_key_from_dotenv()
    key = (from_env or from_dotenv).strip()
    return {
        "configured": bool(key),
        "source": "env" if from_env else ("dotenv" if from_dotenv else "none"),
        "preview": (key[:7] + "...") if key else "",
    }


def _is_deepseek_disable_env_proxy() -> bool:
    """为 True 时强制直连（httpx trust_env=False），不读取系统 HTTP(S)_PROXY。"""
    raw = os.getenv("DEEPSEEK_DISABLE_ENV_PROXY")
    if raw is None or raw == "":
        raw = _read_dotenv_value("DEEPSEEK_DISABLE_ENV_PROXY")
    if not raw:
        return False
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _build_deepseek_client(api_key: str, trust_env: bool) -> OpenAI:
    # 某些本地环境会通过 HTTP(S)_PROXY 走公司/系统代理，可能导致 403 ProxyError。
    # 对这类场景，允许退回不读取环境代理的直连模式。
    return OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com",
        http_client=httpx.Client(trust_env=trust_env),
    )


def _strip_markdown_json_wrapper(text: str) -> str:
    """去掉模型偶发包裹的 ``` / ```json 围栏，便于拼接与 json.loads。"""
    s = (text or "").strip()
    if not s.startswith("```"):
        return s
    lines = s.split("\n")
    if lines and lines[0].strip().startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _extract_json_text(content: str) -> str:
    text = _strip_markdown_json_wrapper(content or "")
    if not text:
        return ""
    s = text.find("{")
    e = text.rfind("}")
    if s >= 0 and e > s:
        return text[s : e + 1]
    return text


def _load_json_object_or_raise(content: str) -> Dict[str, Any]:
    obj = json.loads(_extract_json_text(content))
    if not isinstance(obj, dict):
        raise ValueError("DeepSeek 返回 JSON 不是对象")
    return obj


def _get_chart_min_points() -> int:
    raw = os.getenv("DEEPSEEK_CHART_MIN_POINTS", "95").strip()
    try:
        n = int(raw)
    except ValueError:
        return 95
    return max(1, min(n, 100))


def _chart_continue_max_tokens(base: int) -> int:
    """续写 chartPoints 单独给足输出上限（仍受 DeepSeek 8192 封顶）。"""
    try:
        extra = int(os.getenv("DEEPSEEK_CHART_CONTINUE_MAX_TOKENS", "8192").strip())
    except ValueError:
        extra = 8192
    extra = max(1, min(extra, _DEEPSEEK_MAX_TOKENS_CAP))
    return max(base, extra)


def _merge_chart_points_by_age(
    *lists: Optional[List[Dict[str, Any]]],
) -> List[Dict[str, Any]]:
    """多段 chartPoints 按虚岁 age 合并，后者覆盖同岁。"""
    by_age: Dict[int, Dict[str, Any]] = {}
    for lst in lists:
        if not lst:
            continue
        for p in lst:
            if not isinstance(p, dict):
                continue
            try:
                age = int(p.get("age"))
            except (TypeError, ValueError):
                continue
            by_age[age] = p
    return [by_age[k] for k in sorted(by_age)]


def _try_parse_chart_points_list(full: str) -> Optional[List[Dict[str, Any]]]:
    try:
        return _parse_chart_points_json(full)
    except Exception:
        return None


def _continue_chart_points_suffix(
    client: OpenAI,
    model: str,
    *,
    system_prompt: str,
    user_content: str,
    partial_tail: str,
    max_tokens: int,
    known_count: int,
) -> str:
    """chartPoints 流式/截断后，请模型只输出可拼接到末尾的后续片段。"""
    tail = partial_tail[-8000:] if len(partial_tail) > 8000 else partial_tail
    cont_user = (
        f"当前 chartPoints 已约有 {known_count} 条，但需要 **100 条**（虚岁 1～100 每年一条）。"
        "输出可能被 max_tokens 截断或条数不足。\n"
        "请**只输出**能紧接在上文**最后一个字符之后**拼接的后续内容（通常是半拉对象、逗号后的对象、`]`、`}}` 等），"
        "不要重复已给出的完整元素；**禁止** markdown 代码块（不要 ```）；不要重复整段前缀。\n"
        "若更易一次性写全，也可只输出合法 JSON 对象 `{\"chartPoints\":[...]}`（仅含尚未出现或需覆盖的岁次），不要其它文字。\n\n"
        f"【上文末尾】\n{tail}"
    )
    rsp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content + "\n\n【续写 chartPoints JSON】\n" + cont_user},
        ],
        max_tokens=max_tokens,
        stream=False,
        timeout=180,
    )
    if not rsp.choices:
        return ""
    return (rsp.choices[0].message.content or "").strip()


def _merge_json_with_continuations(
    client: OpenAI,
    model: str,
    *,
    system_prompt: str,
    user_prompt: str,
    initial_content: str,
    max_tokens: int,
    max_rounds: int = 12,
    on_progress: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> Dict[str, Any]:
    """流式 JSON 未收全或截断时，多轮续写拼接后再解析；仍失败则 repair。"""
    combined = (initial_content or "").strip()
    for rnd in range(max_rounds):
        if on_progress and rnd > 0:
            try:
                on_progress(
                    {
                        "phase": "continuing",
                        "chars": len(combined),
                        "round": rnd + 1,
                        "max_rounds": max_rounds,
                    }
                )
            except Exception:
                pass
        try:
            return _load_json_object_or_raise(combined)
        except Exception as e:
            logger.info(
                "DeepSeek JSON 续写轮次 %s/%s 仍无法解析: %s",
                rnd + 1,
                max_rounds,
                e,
            )
        tail = combined[-16000:] if len(combined) > 16000 else combined
        logger.info(
            "DeepSeek JSON 准备续写: round=%s/%s chars=%s tail_chars=%s",
            rnd + 1,
            max_rounds,
            len(combined),
            len(tail),
        )
        suffix = _continue_json_suffix(
            client,
            model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            partial_json=tail,
            max_tokens=max_tokens,
        )
        if not suffix or not str(suffix).strip():
            logger.warning("DeepSeek JSON 续写返回空: round=%s/%s", rnd + 1, max_rounds)
            break
        logger.info("DeepSeek JSON 续写收到后缀: round=%s/%s suffix_chars=%s", rnd + 1, max_rounds, len(suffix))
        combined = combined + suffix
    logger.warning("DeepSeek JSON 续写用尽，尝试 repair（chars=%s）", len(combined))
    if on_progress:
        try:
            on_progress({"phase": "repair", "chars": len(combined)})
        except Exception:
            pass
    return _repair_json_text(client, model, broken_json=combined, max_tokens=max_tokens)


def _complete_chart_points_body(
    client: OpenAI,
    model: str,
    *,
    system_prompt: str,
    user_content: str,
    initial_full: str,
    stream_finish_reason: str,
    max_tokens: int,
) -> List[Dict[str, Any]]:
    """流式收完后：解析 + 条数校验 + 多轮续写；优先拼接而非立刻再打整段非流式请求。"""
    min_pts = _get_chart_min_points()
    full = _strip_markdown_json_wrapper((initial_full or "").strip())
    fr = (stream_finish_reason or "").strip().lower()
    cont_mx = _chart_continue_max_tokens(max_tokens)

    for rnd in range(16):
        pts = _try_parse_chart_points_list(full)
        n = len(pts) if pts else 0
        hit_length_limit = fr == "length"
        logger.info(
            "DeepSeek chart 检查: round=%s/16 parsed=%s count=%s min=%s finish_reason=%s chars=%s",
            rnd + 1,
            pts is not None,
            n,
            min_pts,
            fr or "?",
            len(full),
        )
        # 已够条数且未因 length 截断（或 length 但已凑满 100 条）
        if pts is not None and n >= min_pts:
            if not hit_length_limit or n >= 100:
                return pts
        tail = full[-18000:] if len(full) > 18000 else full
        logger.info(
            "DeepSeek chart 准备续写: round=%s/16 known_count=%s tail_chars=%s cont_max_tokens=%s",
            rnd + 1,
            n,
            len(tail),
            cont_mx,
        )
        suffix = _continue_chart_points_suffix(
            client,
            model,
            system_prompt=system_prompt,
            user_content=user_content,
            partial_tail=tail,
            max_tokens=cont_mx,
            known_count=n,
        )
        suffix_clean = _strip_markdown_json_wrapper((suffix or "").strip())
        if not suffix_clean:
            if pts is not None and n >= min_pts:
                logger.warning(
                    "chartPoints 续写返回空，使用已解析 %s 条（目标≥%s，stream_finish=%s）",
                    n,
                    min_pts,
                    stream_finish_reason or "?",
                )
                return pts
            logger.warning(
                "chartPoints 续写返回空且当前无法凑满: parsed=%s count=%s min=%s",
                pts is not None,
                n,
                min_pts,
            )
            break

        # 模型常返回又一整段 {"chartPoints":[...]}，直接拼接会破坏 JSON；按 age 合并
        standalone = _try_parse_standalone_chart_points(suffix_clean)
        if standalone is not None:
            base_list = pts or []
            merged_pts = _merge_chart_points_by_age(base_list, standalone)
            full = json.dumps({"chartPoints": merged_pts}, ensure_ascii=False)
            fr = ""
            logger.info(
                "DeepSeek chart 续写独立 JSON 合并: round=%s base=%s add=%s merged=%s",
                rnd + 1,
                len(base_list),
                len(standalone),
                len(merged_pts),
            )
            continue

        full = full + suffix_clean
        fr = ""
        logger.info(
            "DeepSeek chartPoints 续写拼接: round=%s/16 suffix_chars=%s total_chars=%s prev_count=%s",
            rnd + 1,
            len(suffix_clean),
            len(full),
            n,
        )

    pts = _try_parse_chart_points_list(full)
    if pts is not None and len(pts) >= min_pts:
        return pts
    if pts is not None and len(pts) > 0:
        logger.warning(
            "chartPoints 续写结束仍不足目标：%s 条（目标≥%s），降级返回",
            len(pts),
            min_pts,
        )
        return pts
    raise ValueError("chartPoints 续写后仍无法解析")


def _continue_json_suffix(
    client: OpenAI,
    model: str,
    *,
    system_prompt: str,
    user_prompt: str,
    partial_json: str,
    max_tokens: int,
) -> str:
    """当 JSON 被截断时，请模型只返回“剩余后缀”以便拼接。"""
    cont_user = (
        "你上一次 JSON 输出被中断。请从中断处继续输出“剩余 JSON 后缀”。\n"
        "要求：\n"
        "1) 只输出后缀，不要重复前文；\n"
        "2) 不要 markdown 代码块；\n"
        "3) 输出必须可与前缀直接拼接成合法 JSON。\n\n"
        f"原始任务：\n{user_prompt}\n\n"
        f"已收到前缀（末尾可能在中间截断）：\n{partial_json}"
    )
    rsp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": cont_user},
        ],
        max_tokens=max_tokens,
        stream=False,
        timeout=120,
    )
    if not rsp.choices:
        return ""
    return (rsp.choices[0].message.content or "").strip()


def _repair_json_text(
    client: OpenAI,
    model: str,
    *,
    broken_json: str,
    max_tokens: int,
) -> Dict[str, Any]:
    """兜底：让模型仅做 JSON 修复，不新增业务内容。"""
    repair_system = (
        "你是 JSON 修复器。你只做语法修复，尽量不改动原字段内容，不要补充不存在的业务数据。"
    )
    repair_user = (
        "请将下面的 JSON 文本修复为“合法 JSON 对象”，只输出 JSON，不要任何解释：\n\n"
        f"{broken_json}"
    )
    rsp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": repair_system},
            {"role": "user", "content": repair_user},
        ],
        response_format={"type": "json_object"},
        max_tokens=max_tokens,
        stream=False,
        timeout=120,
    )
    content = ""
    if rsp.choices:
        content = (rsp.choices[0].message.content or "").strip()
    return _load_json_object_or_raise(content)


def request_deepseek_json(
    system_prompt: str,
    user_prompt: str,
    *,
    on_progress: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> Dict[str, Any]:
    api_key = _get_deepseek_api_key()
    if not api_key:
        raise ValueError("未配置 DEEPSEEK_API_KEY")
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")
    force_direct = _is_deepseek_disable_env_proxy()
    # 默认走系统代理环境变量；DEEPSEEK_DISABLE_ENV_PROXY=1 时全程 trust_env=False，不再自动切换
    use_trust_env = not force_direct
    if force_direct:
        logger.info("DeepSeek: DEEPSEEK_DISABLE_ENV_PROXY enabled, forced direct (trust_env=False)")
    max_tokens = _get_deepseek_max_tokens()
    last_err: Optional[Exception] = None
    for attempt in range(1, 6):
        client = _build_deepseek_client(api_key, trust_env=use_trust_env)
        try:
            logger.info(
                "DeepSeek request start (stream): model=%s attempt=%s/5 trust_env=%s force_direct=%s",
                model,
                attempt,
                use_trust_env,
                force_direct,
            )
            stream = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                max_tokens=max_tokens,
                stream=True,
                timeout=120,
            )

            content = ""
            finish_reason = ""
            th = _StreamProgressThrottler()
            llm_emit = _LlmProgressEmitter(on_progress)
            try:
                for chunk in stream:
                    if not chunk.choices:
                        continue
                    ch0 = chunk.choices[0]
                    if ch0.finish_reason:
                        finish_reason = str(ch0.finish_reason or "")
                    delta = ch0.delta
                    if delta and delta.content:
                        content += delta.content
                        th.maybe_update("[DeepSeek JSON]", content)
                        llm_emit.emit("streaming", len(content))
            finally:
                th.maybe_update("[DeepSeek JSON]", content, force=True)
                llm_emit.force("streaming", len(content))
                _stderr_stream_done()
            content = content.strip()
            if content:
                logger.info(
                    "DeepSeek JSON 流接收完成 attempt=%s finish_reason=%s chars=%s（不记录正文）",
                    attempt,
                    finish_reason or "?",
                    len(content),
                )
            else:
                logger.warning("DeepSeek JSON 流返回空 attempt=%s", attempt)
            if not content:
                raise ValueError("DeepSeek 返回空内容")

            if finish_reason:
                logger.info(
                    "DeepSeek JSON 流结束 finish_reason=%s chars=%s",
                    finish_reason,
                    len(content),
                )
            llm_emit.force("parsing", len(content))
            obj = _merge_json_with_continuations(
                client,
                model,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                initial_content=content,
                max_tokens=max_tokens,
                on_progress=on_progress,
            )
            logger.info("DeepSeek JSON parsed success(attempt=%s)", attempt)
            return obj
        except Exception as e:
            last_err = e
            logger.exception(
                "DeepSeek request failed(attempt=%s/5): %s",
                attempt,
                _format_deepseek_api_error(e),
            )
            # 若未显式强制直连，被系统/公司代理拦截时下一次改为不走环境代理重试。
            if (
                not force_direct
                and use_trust_env
                and (
                    "ProxyError" in repr(e)
                    or "403 Forbidden" in str(e)
                    or "Connection error" in str(e)
                )
            ):
                use_trust_env = False
                logger.warning("DeepSeek fallback to direct connection (trust_env=False)")
            if attempt >= 5:
                break
            # 失败后等待几秒再重试（2s, 4s, 6s, 8s）
            time.sleep(2 * attempt)
        finally:
            try:
                client.close()
            except Exception:
                pass

    logger.error(
        "DeepSeek request exhausted all retries: %s",
        _format_deepseek_api_error(last_err) if last_err else "unknown",
    )
    raise ValueError(f"DeepSeek 调用失败（已重试5次）：{last_err}")


def request_deepseek_text_completion(
    system_prompt: str,
    user_prompt: str,
    *,
    timeout_sec: int = 300,
    on_progress: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> str:
    """普通长文补全（非 JSON），流式拼接。用于「命理师专业分析」等 Markdown 正文。"""
    api_key = _get_deepseek_api_key()
    if not api_key:
        raise ValueError("未配置 DEEPSEEK_API_KEY")
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")
    force_direct = _is_deepseek_disable_env_proxy()
    use_trust_env = not force_direct
    if force_direct:
        logger.info("DeepSeek text: DEEPSEEK_DISABLE_ENV_PROXY enabled, forced direct")
    max_tokens = _get_deepseek_max_tokens()
    last_err: Optional[Exception] = None
    for attempt in range(1, 6):
        client = _build_deepseek_client(api_key, trust_env=use_trust_env)
        try:
            logger.info(
                "DeepSeek text completion start: model=%s attempt=%s/5 trust_env=%s",
                model,
                attempt,
                use_trust_env,
            )
            stream = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=max_tokens,
                stream=True,
                timeout=timeout_sec,
            )
            content = ""
            finish_reason = ""
            th = _StreamProgressThrottler()
            llm_emit = _LlmProgressEmitter(on_progress)
            try:
                for chunk in stream:
                    if not chunk.choices:
                        continue
                    ch0 = chunk.choices[0]
                    if ch0.finish_reason:
                        finish_reason = str(ch0.finish_reason or "")
                    delta = ch0.delta
                    if delta and delta.content:
                        content += delta.content
                        th.maybe_update("[DeepSeek 命理分析]", content)
                        llm_emit.emit("streaming", len(content))
            finally:
                th.maybe_update("[DeepSeek 命理分析]", content, force=True)
                llm_emit.force("streaming", len(content))
                _stderr_stream_done()
            content = content.strip()
            if not content:
                raise ValueError("DeepSeek 返回空内容")
            logger.info(
                "DeepSeek text completion done attempt=%s finish=%s chars=%s",
                attempt,
                finish_reason or "?",
                len(content),
            )
            return content
        except Exception as e:
            last_err = e
            logger.exception(
                "DeepSeek text completion failed(attempt=%s/5): %s",
                attempt,
                _format_deepseek_api_error(e),
            )
            if (
                not force_direct
                and use_trust_env
                and (
                    "ProxyError" in repr(e)
                    or "403 Forbidden" in str(e)
                    or "Connection error" in str(e)
                )
            ):
                use_trust_env = False
                logger.warning("DeepSeek text fallback to direct (trust_env=False)")
            if attempt >= 5:
                break
            time.sleep(2 * attempt)
        finally:
            try:
                client.close()
            except Exception:
                pass

    raise ValueError(
        f"DeepSeek 文本调用失败（已重试5次）：{_format_deepseek_api_error(last_err) if last_err else 'unknown'}"
    )


def _parse_chart_points_json(full_content: str) -> List[Dict[str, Any]]:
    text = _extract_json_text(full_content)
    if not text:
        raise ValueError("chartPoints 响应为空")
    obj = json.loads(text)
    if isinstance(obj, dict) and "chartPoints" in obj:
        pts = obj["chartPoints"]
        if isinstance(pts, list):
            return pts
    raise ValueError("chartPoints 格式无效")


def _try_parse_standalone_chart_points(text: str) -> Optional[List[Dict[str, Any]]]:
    """续写若返回整段 {\"chartPoints\":[...]} 而非纯后缀，单独解析。"""
    s = _strip_markdown_json_wrapper(text or "")
    if not s or not s.lstrip().startswith("{"):
        return None
    try:
        return _parse_chart_points_json(s)
    except Exception:
        return None


def _request_chart_points_non_stream(
    *,
    api_key: str,
    model: str,
    max_tokens: int,
    trust_env: bool,
    system_prompt: str,
    user_content: str,
) -> str:
    client = _build_deepseek_client(api_key, trust_env=trust_env)
    try:
        rsp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            response_format={"type": "json_object"},
            max_tokens=max_tokens,
            stream=False,
            timeout=120,
        )
        if not rsp.choices:
            return ""
        return (rsp.choices[0].message.content or "").strip()
    finally:
        try:
            client.close()
        except Exception:
            pass


def request_deepseek_chart_points_stream(
    system_prompt: str,
    user_prompt: str,
    base_report: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """在完整报告 JSON 就绪后，流式生成 chartPoints；解析失败时回退非流式。"""
    api_key = _get_deepseek_api_key()
    if not api_key:
        raise ValueError("未配置 DEEPSEEK_API_KEY")
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")
    force_direct = _is_deepseek_disable_env_proxy()
    use_trust_env = not force_direct
    if force_direct:
        logger.info("DeepSeek chart: DEEPSEEK_DISABLE_ENV_PROXY enabled, forced direct")
    max_tokens = _get_deepseek_max_tokens()

    report_body = json.dumps(base_report, ensure_ascii=False)
    user_content = (
        f"【用户原始任务】\n{user_prompt}\n\n"
        f"【完整报告 JSON（chartPoints 为空）】\n{report_body}"
    )

    last_err: Optional[Exception] = None
    for attempt in range(1, 6):
        client: Optional[OpenAI] = None
        try:
            client = _build_deepseek_client(api_key, trust_env=use_trust_env)
            logger.info(
                "DeepSeek chart stream start: model=%s attempt=%s/5 trust_env=%s",
                model,
                attempt,
                use_trust_env,
            )
            stream = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.1,
                max_tokens=max_tokens,
                stream=True,
                timeout=120,
            )
            full = ""
            chart_finish_reason = ""
            th = _StreamProgressThrottler()
            try:
                for chunk in stream:
                    if not chunk.choices:
                        continue
                    ch0 = chunk.choices[0]
                    if ch0.finish_reason:
                        chart_finish_reason = str(ch0.finish_reason or "")
                    delta = ch0.delta
                    if delta and delta.content:
                        full += delta.content
                        th.maybe_update("[DeepSeek K线]", full)
            finally:
                th.maybe_update("[DeepSeek K线]", full, force=True)
                _stderr_stream_done()
            logger.info(
                "DeepSeek chart 流接收完成 attempt=%s chars=%s finish_reason=%s（不记录正文）",
                attempt,
                len(full),
                chart_finish_reason or "?",
            )
            if not full:
                logger.warning("DeepSeek chart 流返回空 attempt=%s", attempt)

            try:
                return _complete_chart_points_body(
                    client,
                    model,
                    system_prompt=system_prompt,
                    user_content=user_content,
                    initial_full=full,
                    stream_finish_reason=chart_finish_reason,
                    max_tokens=max_tokens,
                )
            except Exception as parse_err:
                logger.warning(
                    "DeepSeek chart 流式+续写仍失败(attempt=%s): %s；改用非流式整段兜底（避免与续写重复）",
                    attempt,
                    parse_err,
                )
                logger.info("DeepSeek chart 触发非流式兜底: attempt=%s", attempt)
                fallback_text = _request_chart_points_non_stream(
                    api_key=api_key,
                    model=model,
                    max_tokens=max_tokens,
                    trust_env=use_trust_env,
                    system_prompt=system_prompt,
                    user_content=user_content,
                )
                if fallback_text:
                    try:
                        logger.info(
                            "DeepSeek chart 非流式返回: attempt=%s chars=%s，进入续写/校验",
                            attempt,
                            len(fallback_text),
                        )
                        return _complete_chart_points_body(
                            client,
                            model,
                            system_prompt=system_prompt,
                            user_content=user_content,
                            initial_full=fallback_text,
                            stream_finish_reason="stop",
                            max_tokens=max_tokens,
                        )
                    except Exception as e2:
                        last_err = e2
                        logger.warning(
                            "DeepSeek chart 非流式+续写失败(attempt=%s): %s",
                            attempt,
                            e2,
                        )
                else:
                    last_err = parse_err
        except Exception as e:
            last_err = e
            logger.exception(
                "DeepSeek chart stream request failed(attempt=%s/5): %s",
                attempt,
                _format_deepseek_api_error(e),
            )
            if (
                not force_direct
                and use_trust_env
                and (
                    "ProxyError" in repr(e)
                    or "403 Forbidden" in str(e)
                    or "Connection error" in str(e)
                )
            ):
                use_trust_env = False
                logger.warning("DeepSeek chart fallback to direct (trust_env=False)")
        finally:
            if client is not None:
                try:
                    client.close()
                except Exception:
                    pass

        if attempt < 5:
            time.sleep(2 * attempt)

    logger.error(
        "DeepSeek chartPoints exhausted all retries: %s",
        _format_deepseek_api_error(last_err) if last_err else "unknown",
    )
    raise ValueError(f"DeepSeek chartPoints 生成失败（已重试5次）：{last_err}")

