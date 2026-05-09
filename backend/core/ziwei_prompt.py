# -*- coding: utf-8 -*-
"""将 iztro 紫微星盘 JSON 格式化为供 LLM 使用的固定中文文本。"""

from __future__ import annotations

from typing import Any, Dict, List, Set

# 与产品约定一致：命宫起逆时针十二宫展示顺序
PALACE_ORDER: List[str] = [
    "命宫",
    "兄弟",
    "夫妻",
    "子女",
    "财帛",
    "疾厄",
    "迁移",
    "仆役",
    "官禄",
    "田宅",
    "福德",
    "父母",
]

_STAR_KEYS = ("majorStars", "minorStars", "adjectiveStars")


def _collect_star_names(palace: Dict[str, Any]) -> List[str]:
    names: List[str] = []
    seen: Set[str] = set()
    for key in _STAR_KEYS:
        arr = palace.get(key)
        if not isinstance(arr, list):
            continue
        for it in arr:
            if not isinstance(it, dict):
                continue
            raw = str(it.get("name") or "").strip()
            if not raw or raw in seen:
                continue
            seen.add(raw)
            names.append(raw)
    return names


def format_ziwei_astrolabe_for_prompt(astrolabe: Dict[str, Any]) -> str:
    """
    将 iztro 返回的 astrolabe 对象格式化为：

    紫微命盘信息：
    十二宫位星曜分布：
    命宫：…
    …
    """
    if not isinstance(astrolabe, dict):
        return ""

    palaces = astrolabe.get("palaces")
    if not isinstance(palaces, list) or not palaces:
        return ""

    by_name: Dict[str, Dict[str, Any]] = {}
    for p in palaces:
        if not isinstance(p, dict):
            continue
        nm = str(p.get("name") or "").strip()
        if nm:
            by_name[nm] = p

    lines: List[str] = ["紫微命盘信息：", "十二宫位星曜分布："]
    for pname in PALACE_ORDER:
        p = by_name.get(pname)
        if not p:
            lines.append(f"{pname}：—")
            continue
        star_names = _collect_star_names(p)
        if star_names:
            lines.append(f"{pname}：{' '.join(star_names)}")
        else:
            lines.append(f"{pname}：—")

    return "\n".join(lines) + "\n"
