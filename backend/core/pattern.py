# -*- coding: utf-8 -*-
"""
格局与用神：根据月令藏干透出取格；身旺用克泄耗，身弱用生扶
依据《四柱预测学》第十一章 论时间、格局、用神
"""

from typing import List, Tuple

from . import constants as C
from .strength import score_strength


# 十神：日干对其它干的关系（比肩、劫财、食神、伤官、偏财、正财、七杀、正官、偏印、正印）
# 同我=比劫，我生=食伤，我克=财，克我=官杀，生我=印
def get_shi_shen(ri_gan: str, other_gan: str) -> str:
    """日干对另一天干的十神"""
    ri_wx = C.get_wuxing(ri_gan, True)
    other_wx = C.get_wuxing(other_gan, True)
    ri_yinyang = C.TIAN_GAN_YINYANG.get(ri_gan, 0)
    other_yinyang = C.TIAN_GAN_YINYANG.get(other_gan, 0)
    if other_wx == ri_wx:
        return "比肩" if ri_yinyang == other_yinyang else "劫财"
    if C.wuxing_sheng(ri_wx) == other_wx:
        return "食神" if ri_yinyang == other_yinyang else "伤官"
    if C.wuxing_ke(ri_wx) == other_wx:
        return "偏财" if ri_yinyang == other_yinyang else "正财"
    if C.wuxing_ke(other_wx) == ri_wx:
        return "七杀" if ri_yinyang == other_yinyang else "正官"
    if C.wuxing_sheng(other_wx) == ri_wx:
        return "偏印" if ri_yinyang == other_yinyang else "正印"
    return ""


def get_shi_shen_for_zhi(ri_gan: str, zhi: str) -> str:
    """
    地支相对日主的十神：五行取地支本象（DI_ZHI_WUXING），正偏取地支阴阳（DI_ZHI_YINYANG）
    与日主天干阴阳比较。与前端 baziDisplay.getShiShenForZhi 一致。
    """
    if not ri_gan or not zhi:
        return ""
    ri_wx = C.get_wuxing(ri_gan, True)
    other_wx = C.DI_ZHI_WUXING.get(zhi, "")
    ri_yy = C.TIAN_GAN_YINYANG.get(ri_gan, 0)
    other_yy = C.DI_ZHI_YINYANG.get(zhi, 0)
    if not ri_wx or not other_wx:
        return ""
    if other_wx == ri_wx:
        return "比肩" if ri_yy == other_yy else "劫财"
    if C.wuxing_sheng(ri_wx) == other_wx:
        return "食神" if ri_yy == other_yy else "伤官"
    if C.wuxing_ke(ri_wx) == other_wx:
        return "偏财" if ri_yy == other_yy else "正财"
    if C.wuxing_ke(other_wx) == ri_wx:
        return "七杀" if ri_yy == other_yy else "正官"
    if C.wuxing_sheng(other_wx) == ri_wx:
        return "偏印" if ri_yy == other_yy else "正印"
    return ""


def get_ge_ju(ri_gan: str, yue_zhu: str, si_zhu: List[str]) -> str:
    """
    取格局：以月令藏干透出为主。
    正官格、七杀格、正财格、偏财格、食神格、伤官格、正印格、偏印格、比肩格、劫财格
    """
    yue_zhi = yue_zhu[1]
    zang = C.get_zang_gan(yue_zhi)
    if not zang:
        return "普通格局"
    # 透干：四柱天干中出现月令藏干
    tian_gan_list = [gz[0] for gz in si_zhu]
    for z in zang:
        if z in tian_gan_list:
            shen = get_shi_shen(ri_gan, z)
            if shen:
                return shen + "格"
    return "月令本气" + C.get_wuxing(zang[0], True) + "格"


def get_yong_shen(ri_gan: str, strength_level: str, si_zhu: List[str]) -> Tuple[str, int]:
    """
    取用神。身旺用官杀/食伤/财（克泄耗）；身弱用印/比劫（生扶）。
    返回 (用神描述, 强度0-100)
    """
    ri_wx = C.get_wuxing(ri_gan, True)
    # 用神五行
    if strength_level in ("极旺", "旺"):
        # 克泄耗：官杀(克我)、食伤(泄我)、财(我克)
        ke_wo = C.wuxing_ke(ri_wx)
        xie_wo = C.WUXING_SHENG.get(ri_wx, "")
        wo_ke = C.wuxing_ke(C.wuxing_ke(ri_wx)) if ke_wo else ""
        yong_wx_options = [ke_wo, xie_wo, wo_ke]
        yong_desc = "官杀、食伤、财星"
    elif strength_level in ("弱", "极弱"):
        sheng_wo = next((k for k, v in C.WUXING_SHENG.items() if v == ri_wx), ri_wx)
        yong_wx_options = [sheng_wo, ri_wx]
        yong_desc = "印星、比劫"
    else:
        yong_desc = "调候、平衡"
        sheng_wo = next((k for k, v in C.WUXING_SHENG.items() if v == ri_wx), ri_wx)
        yong_wx_options = [sheng_wo, ri_wx]
    # 看命局中是否有用神
    strength = 0
    for gz in si_zhu:
        if C.get_wuxing(gz[0], True) in yong_wx_options:
            strength += 25
        for z in C.get_zang_gan(gz[1]):
            if C.get_wuxing(z, True) in yong_wx_options:
                strength += 10
                break
    strength = min(100, strength)
    return yong_desc, strength
