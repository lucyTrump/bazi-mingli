# -*- coding: utf-8 -*-
"""
将项目排盘结果填入 ai-any-template.md，生成发给 DeepSeek 的 user prompt。
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_FILE = ROOT_DIR / "ai-any-template.md"
PLACEHOLDER = "{{{用项目的排盘结果数据填补}}}"


def _json_pretty(obj: Any, max_len: int = 12000) -> str:
    try:
        s = json.dumps(obj, ensure_ascii=False, indent=2)
    except TypeError:
        s = str(obj)
    if len(s) > max_len:
        return s[: max_len - 20] + "\n…（已截断）"
    return s


def _shi_shen_bundle_lines(bundle: Dict[str, Any]) -> List[str]:
    lines: List[str] = []
    order = ("年柱", "月柱", "日柱", "时柱")
    for k in order:
        b = bundle.get(k)
        if not isinstance(b, dict):
            continue
        gz = str(b.get("干支") or "").strip()
        tg = str(b.get("天干十神") or "").strip()
        dz = str(b.get("地支十神") or "").strip()
        lines.append(f"- {k} {gz}：天干十神「{tg}」；地支本气十神「{dz}」")
        zg = b.get("藏干")
        if isinstance(zg, list) and zg:
            parts = []
            for it in zg:
                if not isinstance(it, dict):
                    continue
                g = str(it.get("干") or "").strip()
                ss = str(it.get("十神") or "").strip()
                if g:
                    parts.append(f"{g}({ss})" if ss else g)
            if parts:
                lines.append(f"  藏干：{'、'.join(parts)}")
    return lines


def build_paipan_data_block(
    report_data: Dict[str, Any],
    si_zhu_shi_shen: Dict[str, Any],
    *,
    ziwei_prompt_text: str = "",
) -> str:
    """结构化排盘详情（供替换模版占位符）。"""
    lines: List[str] = []
    inp = report_data.get("输入") or {}
    solar = inp.get("阳历出生") or {}
    lunar = inp.get("阴历出生")
    gender = inp.get("性别", "")
    jie = inp.get("是否按节气排盘")
    lines.append("【出生资料】")
    lines.append(f"- 性别：{gender}")
    lines.append(f"- 阳历：{solar.get('文本', '')}")
    if lunar and isinstance(lunar, dict):
        lines.append(f"- 阴历：{lunar.get('文本', '')}")
    lines.append(f"- 排盘：{'按节气（节令换月）' if jie else '公历近似' if jie is False else '—'}")
    lines.append("")

    sz = report_data.get("四柱") or {}
    ny = report_data.get("四柱纳音") or {}
    lines.append("【四柱与纳音】")
    for k in ("年柱", "月柱", "日柱", "时柱"):
        gz = str(sz.get(k) or "").strip()
        nn = str(ny.get(k) or "").strip() if isinstance(ny, dict) else ""
        if gz:
            lines.append(f"- {k}：{gz}" + (f"　纳音：{nn}" if nn else ""))
    lines.append(f"- 日主：{report_data.get('日主', '')}")
    lines.append("")

    lines.append("【格局与旺衰用神】")
    lines.append(f"- 格局：{report_data.get('格局') or report_data.get('pattern', '')}")
    lines.append(f"- 旺衰：{report_data.get('strength', '')}（得分：{report_data.get('旺衰得分', '—')}）")
    lines.append(f"- 用神：{report_data.get('用神') or report_data.get('usefulGod', '')}")
    lines.append("")

    lines.append("【神煞】")
    lines.append(_json_pretty(report_data.get("神煞") or {}))
    lines.append("")

    lines.append("【八字干支刑冲合害（含天干五合）】")
    lines.append(str(report_data.get("八字刑冲合害") or "—"))
    lines.append("")
    lines.append("【地支刑冲合害破】")
    lines.append(str(report_data.get("地支刑冲合害破") or "—"))
    lines.append("")

    lines.append("【四柱十神与藏干】")
    lines.extend(_shi_shen_bundle_lines(si_zhu_shi_shen) or ["—"])
    lines.append("")

    lines.append("【大运】（起止岁数与干支、十神简述）")
    dy = report_data.get("大运") or []
    if isinstance(dy, list) and dy:
        for i, step in enumerate(dy[:12], 1):
            if not isinstance(step, dict):
                continue
            g = step.get("干支", "")
            lines.append(
                f"- 第{i}步 {g}　{step.get('起岁', '')}–{step.get('止岁', '')}岁　"
                f"{step.get('十神', '')}　{step.get('吉凶', '')}"
            )
    else:
        lines.append("—")
    lines.append("")

    lines.append("【当前大运与流年】")
    lines.append(f"- 当前大运：{report_data.get('当前大运', '—')}")
    lines.append(f"- 流年：{report_data.get('流年', '—')}")
    lines.append("")

    lines.append("【胎元与命宫】")
    lines.append(f"- 胎元：{report_data.get('胎元', '—')}")
    lines.append(f"- 命宫：{report_data.get('命宫', '—')}　{report_data.get('命宫简述', '')}")
    lines.append("")

    zt = (ziwei_prompt_text or "").strip()
    if zt:
        lines.append("【紫微斗数本命盘】（与四柱并行参考；论命以你方体系为准）")
        lines.append(zt)
        lines.append("")

    lines.append("【本地算法完整报告文本摘要】（书理一致，供交叉参考；分析时以你方体系为主）")
    rt = report_data.get("_report_text_excerpt")
    if not rt:
        # 由调用方注入；若无则略
        lines.append("（略，可仅依据上文结构化数据推演）")
    else:
        lines.append(str(rt))

    return "\n".join(lines)


def build_professional_analysis_prompts(
    report_data: Dict[str, Any],
    si_zhu_shi_shen: Dict[str, Any],
    *,
    report_text_excerpt: Optional[str] = None,
    report_text_excerpt_max: int = 6000,
    ziwei_prompt_text: str = "",
) -> Tuple[str, str]:
    """
    返回 (system_prompt, user_prompt)。
    report_data 为 generate_report 的完整字典；si_zhu_shi_shen 与 core.四柱十神 一致。
    report_text_excerpt 建议传入 report_to_text(report_data) 的截断版，避免循环 import。
    """
    rd = dict(report_data)
    if report_text_excerpt:
        rd["_report_text_excerpt"] = report_text_excerpt[:report_text_excerpt_max] + (
            "\n…（下文已截断）" if len(report_text_excerpt) > report_text_excerpt_max else ""
        )
    else:
        rd["_report_text_excerpt"] = None

    block = build_paipan_data_block(rd, si_zhu_shi_shen, ziwei_prompt_text=ziwei_prompt_text)

    if TEMPLATE_FILE.is_file():
        template = TEMPLATE_FILE.read_text(encoding="utf-8")
        if PLACEHOLDER in template:
            user_prompt = template.replace(PLACEHOLDER, block.strip(), 1)
        else:
            user_prompt = template.rstrip() + "\n\n### 排盘结果（项目数据）：\n\n" + block
    else:
        user_prompt = (
            "请以专业四柱命理师身份，按常见十系统分析以下排盘。\n\n### 排盘结果：\n\n" + block
        )

    system_prompt = (
        "你是一位资深四柱命理师，熟悉子平与《四柱预测学》体系，并具备紫微斗数解盘能力。"
        "请严格基于用户提供的排盘结构化数据与摘要文本展开论述，用简体中文，分条清晰；"
        "勿编造盘中不存在的干支；对书中未给出的身宫等若无法推算可如实说明流派差异。"
        "当用户提示词中出现「紫微斗数本命盘」或「紫微命盘信息」及十二宫星曜分布时，必须在第11节专门分析紫微，并在综合论断中与四柱相互收束；不得仅略读或省略。"
    )
    return system_prompt, user_prompt
