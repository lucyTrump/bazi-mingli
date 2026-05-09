# -*- coding: utf-8 -*-
"""
四柱天干、地支、藏干十神（与前端展示及 pattern.get_shi_shen / get_shi_shen_for_zhi 一致），供 core 一并返回。
"""

from __future__ import annotations

from typing import Any, Dict, List

from . import constants as C
from . import pattern as P

PILLAR_KEYS = ("年柱", "月柱", "日柱", "时柱")


def _ri_gan_from_ri_zhu(ri_zhu: str) -> str:
    s = (ri_zhu or "").strip()
    return s[0] if s else ""


def build_si_zhu_shi_shen_bundle(si_zhu: Dict[str, Any], ri_zhu: str) -> Dict[str, Any]:
    """
    返回 { "年柱": { "干支", "天干十神", "地支十神", "藏干": [{"干","十神"}, ...] }, ... }
    """
    ri_gan = _ri_gan_from_ri_zhu(ri_zhu)
    out: Dict[str, Any] = {}
    for i, key in enumerate(PILLAR_KEYS):
        gz = str((si_zhu or {}).get(key) or "").strip()
        stem, branch = (gz[0], gz[1]) if len(gz) >= 2 else ("", "")
        stem_ss = ""
        if stem and ri_gan:
            if i == 2 and stem == ri_gan:
                stem_ss = "日主"
            else:
                stem_ss = P.get_shi_shen(ri_gan, stem) or ""
        branch_ss = P.get_shi_shen_for_zhi(ri_gan, branch) if (ri_gan and branch) else ""
        zang_list: List[Dict[str, str]] = []
        for zg in C.get_zang_gan(branch):
            zang_list.append(
                {
                    "干": zg,
                    "十神": P.get_shi_shen(ri_gan, zg) or "",
                }
            )
        out[key] = {
            "干支": gz,
            "天干十神": stem_ss,
            "地支十神": branch_ss,
            "藏干": zang_list,
        }
    return out
