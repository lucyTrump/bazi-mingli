# -*- coding: utf-8 -*-
"""
四柱八字天干地支刑冲合害（及天干五合、地支三刑、地支六破）摘要。
地支专项：冲、害、六合、自刑、三刑、破——供排盘「刑冲合害」区块。
"""

from typing import Callable, List, Tuple

from . import constants as C

_GAN_NAMES = ("年干", "月干", "日干", "时干")
_ZHI_NAMES = ("年支", "月支", "日支", "时支")

# 天干五合
_GAN_WU_HE: Tuple[Tuple[str, str], ...] = (
    ("甲", "己"),
    ("乙", "庚"),
    ("丙", "辛"),
    ("丁", "壬"),
    ("戊", "癸"),
)

# 地支六合（与 theory_blocks 一致）
_ZHI_LIU_HE: Tuple[Tuple[str, str], ...] = (
    ("子", "丑"),
    ("寅", "亥"),
    ("卯", "戌"),
    ("辰", "酉"),
    ("巳", "申"),
    ("午", "未"),
)

# 地支相刑：子卯；寅巳申互刑；丑未戌互刑
_ZHI_XING_PAIRS: Tuple[Tuple[str, str], ...] = (
    ("子", "卯"),
    ("卯", "子"),
    ("寅", "巳"),
    ("巳", "寅"),
    ("寅", "申"),
    ("申", "寅"),
    ("巳", "申"),
    ("申", "巳"),
    ("丑", "未"),
    ("未", "丑"),
    ("丑", "戌"),
    ("戌", "丑"),
    ("未", "戌"),
    ("戌", "未"),
)


def _four_gan_zhi(si_zhu: List[str]) -> Tuple[List[str], List[str]]:
    gans: List[str] = []
    zhis: List[str] = []
    for gz in si_zhu[:4]:
        if len(gz) >= 2:
            gans.append(gz[0])
            zhis.append(gz[1])
        elif len(gz) == 1:
            gans.append(gz[0])
            zhis.append("")
        else:
            gans.append("")
            zhis.append("")
    while len(gans) < 4:
        gans.append("")
        zhis.append("")
    return gans, zhis


def _add_zhi_pair_relations(
    i: int,
    j: int,
    zi: str,
    zj: str,
    add: Callable[[str, str], None],
) -> None:
    """单对地支之间的冲、害、六合、自刑、三刑、破。"""
    for x, y in C.ZHI_CHONG:
        if (zi == x and zj == y) or (zi == y and zj == x):
            add(
                f"{_ZHI_NAMES[i]}{zi}与{_ZHI_NAMES[j]}{zj}相冲",
                f"chong_{i}_{j}",
            )
    for x, y in C.ZHI_HAI:
        if (zi == x and zj == y) or (zi == y and zj == x):
            add(
                f"{_ZHI_NAMES[i]}{zi}与{_ZHI_NAMES[j]}{zj}相害",
                f"hai_{i}_{j}",
            )
    for x, y in _ZHI_LIU_HE:
        if (zi == x and zj == y) or (zi == y and zj == x):
            add(
                f"{_ZHI_NAMES[i]}{zi}与{_ZHI_NAMES[j]}{zj}六合",
                f"liuhe_{i}_{j}",
            )
    for x, y in C.ZHI_PO:
        if (zi == x and zj == y) or (zi == y and zj == x):
            add(
                f"{_ZHI_NAMES[i]}{zi}与{_ZHI_NAMES[j]}{zj}相破",
                f"po_{i}_{j}",
            )
    if zi == zj and zi in ("辰", "午", "酉", "亥"):
        add(
            f"{_ZHI_NAMES[i]}{zi}与{_ZHI_NAMES[j]}{zj}自刑",
            f"zixing_{i}_{j}",
        )
    for x, y in _ZHI_XING_PAIRS:
        if (zi == x and zj == y) or (zi == y and zj == x):
            add(
                f"{_ZHI_NAMES[i]}{zi}与{_ZHI_NAMES[j]}{zj}相刑",
                f"xing_{i}_{j}",
            )
            break


def collect_zhi_xing_chong_he_hai_po_tags(si_zhu: List[str]) -> List[str]:
    """仅四柱地支：刑、冲、合（六合）、害、破、自刑。"""
    _, zhis = _four_gan_zhi(si_zhu)
    seen: set = set()
    out: List[str] = []

    def add(s: str, key: str) -> None:
        if key in seen:
            return
        seen.add(key)
        out.append(s)

    for i in range(4):
        for j in range(i + 1, 4):
            zi, zj = zhis[i], zhis[j]
            if not zi or not zj:
                continue
            _add_zhi_pair_relations(i, j, zi, zj, add)
    return out


def format_zhi_xing_chong_he_hai_po_one_line(si_zhu: List[str]) -> str:
    """地支刑冲合害破一行摘要。"""
    tags = collect_zhi_xing_chong_he_hai_po_tags(si_zhu)
    if not tags:
        return "四柱地支无显著刑、冲、合、害、破（含自刑、三刑）关系。"
    return "；".join(tags)


def collect_bazi_relation_tags(si_zhu: List[str]) -> List[str]:
    """天干五合 + 地支刑冲合害破等（全八字）。"""
    gans, zhis = _four_gan_zhi(si_zhu)
    seen: set = set()
    out: List[str] = []

    def add(s: str, key: str) -> None:
        if key in seen:
            return
        seen.add(key)
        out.append(s)

    for i in range(4):
        for j in range(i + 1, 4):
            gi, gj = gans[i], gans[j]
            if gi and gj:
                for a, b in _GAN_WU_HE:
                    if (gi == a and gj == b) or (gi == b and gj == a):
                        add(
                            f"{_GAN_NAMES[i]}{gi}与{_GAN_NAMES[j]}{gj}五合",
                            f"he_gan_{i}_{j}",
                        )
            zi, zj = zhis[i], zhis[j]
            if not zi or not zj:
                continue
            _add_zhi_pair_relations(i, j, zi, zj, add)

    return out


def format_bazi_relations_one_line(si_zhu: List[str]) -> str:
    """八字刑冲合害（含天干五合、地支含破）一行摘要；无显著关系时返回说明语。"""
    tags = collect_bazi_relation_tags(si_zhu)
    if not tags:
        return "四柱干支无显著冲、合、刑、害、破（天干五合同理未见）。"
    return "；".join(tags)
