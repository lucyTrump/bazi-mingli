# -*- coding: utf-8 -*-
"""
日干旺衰判断：得令、得地、得生、得助
依据《四柱预测学》第六章 干支应用 - 天干通变
"""

from typing import List, Tuple

from . import constants as C


def get_de_ling(ri_gan: str, yue_zhi: str) -> bool:
    """得令：月支本气是否生扶日干（月令五行生或同五行）"""
    ri_wx = C.get_wuxing(ri_gan, True)
    yue_wx = C.get_wuxing(yue_zhi, False)
    zang = C.get_zang_gan(yue_zhi)
    if not zang:
        return False
    ben_qi = zang[0]
    ben_wx = C.get_wuxing(ben_qi, True)
    if ri_wx == ben_wx:
        return True
    if C.wuxing_sheng(ben_wx) == ri_wx:
        return True
    return False


def get_de_di(ri_gan: str, si_zhu: List[str]) -> int:
    """得地：日干在四柱地支是否有根（通根）。返回根的数量/强度（0-4）"""
    count = 0
    for i, gz in enumerate(si_zhu):
        zhi = gz[1]
        for zang in C.get_zang_gan(zhi):
            if C.get_wuxing(zang, True) == C.get_wuxing(ri_gan, True):
                w = 4 - i  # 年1 月4 日3 时2 权重
                count += max(1, w)
                break
    return min(count, 4)


def get_de_sheng(ri_gan: str, si_zhu: List[str]) -> int:
    """得生：是否有印绶生（正偏印：生我之五行）"""
    ri_wx = C.get_wuxing(ri_gan, True)
    sheng_wo = C.WUXING_SHENG.get(ri_wx, "")
    if not sheng_wo:
        return 0
    count = 0
    for gz in si_zhu:
        if C.get_wuxing(gz[0], True) == sheng_wo:
            count += 1
        for zang in C.get_zang_gan(gz[1]):
            if C.get_wuxing(zang, True) == sheng_wo:
                count += 1
                break
    return min(count, 3)


def get_de_zhu(ri_gan: str, si_zhu: List[str]) -> int:
    """得助：是否有比劫帮身（同五行）"""
    ri_wx = C.get_wuxing(ri_gan, True)
    count = 0
    for gz in si_zhu:
        if C.get_wuxing(gz[0], True) == ri_wx:
            count += 1
        for zang in C.get_zang_gan(gz[1]):
            if C.get_wuxing(zang, True) == ri_wx:
                count += 1
                break
    return min(count, 3)


def score_strength(
    ri_gan: str,
    si_zhu: List[str]
) -> Tuple[str, int]:
    """
    综合得分判断旺衰等级。
    返回 (等级, 分数0-100)。
    等级：极旺 / 旺 / 中和 / 弱 / 极弱
    """
    de_ling = 1 if get_de_ling(ri_gan, si_zhu[1][1]) else 0
    de_di = get_de_di(ri_gan, si_zhu)
    de_sheng = get_de_sheng(ri_gan, si_zhu)
    de_zhu = get_de_zhu(ri_gan, si_zhu)
    # 得令权重高，得地次之，得生得助再次
    score = de_ling * 30 + min(de_di, 3) * 20 + de_sheng * 15 + de_zhu * 15
    # 克泄耗会减分（简化：只看日干被克、被泄）
    ri_wx = C.get_wuxing(ri_gan, True)
    ke_wo = C.wuxing_ke(ri_wx)
    xie_wo = C.WUXING_SHENG[ri_wx]
    for gz in si_zhu:
        for zang in C.get_zang_gan(gz[1]):
            wx = C.get_wuxing(zang, True)
            if wx == ke_wo or wx == xie_wo:
                score -= 5
    score = max(0, min(100, score))
    if score >= 75:
        level = "极旺"
    elif score >= 55:
        level = "旺"
    elif score >= 45:
        level = "中和"
    elif score >= 25:
        level = "弱"
    else:
        level = "极弱"
    return level, score
