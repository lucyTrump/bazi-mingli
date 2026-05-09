# -*- coding: utf-8 -*-
"""
神煞检测：天乙贵人、天德贵人、月德贵人、文昌、禄神、华盖、羊刃、咸池、空亡、孤辰寡宿等
依据《四柱预测学》第九章 论吉神、第十章 论凶煞
"""

from typing import List, Dict, Any

from . import constants as C


def check_tian_de_gui_ren(ganzhi_list: List[str]) -> List[Dict[str, str]]:
    """天德贵人：由月支定所喜之干或支，四柱逢之即入命。返回 {\"柱\": 整柱, \"位\": \"干\"|\"支\"} 供 UI 标在对应字侧。"""
    if len(ganzhi_list) < 2:
        return []
    yue_zhi = ganzhi_list[1][1]
    rule = C.TIAN_DE_BY_YUE_ZHI.get(yue_zhi)
    if not rule:
        return []
    kind, target = rule
    found: List[Dict[str, str]] = []
    for gz in ganzhi_list:
        if len(gz) < 2:
            continue
        if kind == "干" and gz[0] == target:
            found.append({"柱": gz, "位": "干"})
        elif kind == "支" and gz[1] == target:
            found.append({"柱": gz, "位": "支"})
    return found


def check_yue_de_gui_ren(ganzhi_list: List[str]) -> List[Dict[str, str]]:
    """月德贵人：月支在三合局内，四柱天干见月德干即入命（标在天干）。"""
    if len(ganzhi_list) < 2:
        return []
    yue_zhi = ganzhi_list[1][1]
    target_gan = ""
    for triad, gan in C.YUE_DE_TRIADS:
        if yue_zhi in triad:
            target_gan = gan
            break
    if not target_gan:
        return []
    return [
        {"柱": gz, "位": "干"}
        for gz in ganzhi_list
        if len(gz) >= 2 and gz[0] == target_gan
    ]


def check_tian_yi_gui_ren(ganzhi_list: List[str], base_gan: str = None) -> List[str]:
    """天乙贵人：以年干或日干查。返回命盘中出现的贵人地支列表。"""
    if base_gan is None and len(ganzhi_list) >= 3:
        base_gan = ganzhi_list[2][0]
    elif base_gan is None:
        return []
    gui_zhi = C.TIAN_YI_GUI_REN.get(base_gan, [])
    found = []
    for gz in ganzhi_list:
        if gz[1] in gui_zhi:
            found.append(gz)
    return found


def check_wen_chang(ganzhi_list: List[str], base_gan: str = None) -> List[str]:
    """文昌贵人"""
    if base_gan is None and len(ganzhi_list) >= 3:
        base_gan = ganzhi_list[2][0]
    zhi = C.WEN_CHANG.get(base_gan, "")
    if not zhi:
        return []
    return [gz for gz in ganzhi_list if gz[1] == zhi]


def check_lu_shen(ganzhi_list: List[str], base_gan: str = None) -> List[str]:
    """禄神"""
    if base_gan is None and len(ganzhi_list) >= 3:
        base_gan = ganzhi_list[2][0]
    zhi = C.LU_SHEN.get(base_gan, "")
    return [gz for gz in ganzhi_list if gz[1] == zhi]


def check_yang_ren(ganzhi_list: List[str], base_gan: str = None) -> List[str]:
    """羊刃"""
    if base_gan is None and len(ganzhi_list) >= 3:
        base_gan = ganzhi_list[2][0]
    zhi = C.YANG_REN.get(base_gan, "")
    return [gz for gz in ganzhi_list if zhi and gz[1] == zhi]


def _get_san_zhi(ganzhi_list: List[str]) -> List[str]:
    return [gz[1] for gz in ganzhi_list]


def check_hua_gai(ganzhi_list: List[str]) -> List[str]:
    """华盖：寅午戌见戌等"""
    zhi_list = _get_san_zhi(ganzhi_list)
    for key, val in C.HUA_GAI.items():
        if set(key) & set(zhi_list):
            return [gz for gz in ganzhi_list if gz[1] == val]
    return []


def check_xian_chi(ganzhi_list: List[str]) -> List[str]:
    """咸池（桃花）"""
    zhi_list = _get_san_zhi(ganzhi_list)
    for key, val in C.XIAN_CHI.items():
        if set(key) & set(zhi_list):
            return [gz for gz in ganzhi_list if gz[1] == val]
    return []


def check_kong_wang(ri_zhu: str, nian_zhu: str) -> Dict[str, Any]:
    """空亡：以日柱或年柱查旬空"""
    xun = C.get_xun_shou(ri_zhu)
    kw = C.XUN_KONG.get(xun, ("", ""))
    has_kong = []
    for gz in [ri_zhu, nian_zhu]:
        if gz[1] in kw:
            has_kong.append(gz)
    return {"空亡地支": list(kw), "命局逢空": has_kong}


def check_gu_gua(ganzhi_list: List[str]) -> Dict[str, Any]:
    """孤辰寡宿"""
    zhi_list = _get_san_zhi(ganzhi_list)
    for key, val in C.GU_CHEN_GUA_SU.items():
        if set(key) & set(zhi_list):
            return {"孤辰": val[0], "寡宿": val[1], "说明": "主孤独、晚婚或配偶缘薄"}
    return {}


def check_yi_ma(ganzhi_list: List[str]) -> List[str]:
    """驿马"""
    zhi_list = _get_san_zhi(ganzhi_list)
    for key, val in C.YI_MA.items():
        if set(key) & set(zhi_list):
            return [gz for gz in ganzhi_list if gz[1] == val]
    return []


def run_all_shensha(si_zhu: List[str], ri_gan: str = None, nian_zhu: str = None, ri_zhu: str = None) -> Dict[str, Any]:
    """汇总所有神煞检测结果"""
    if ri_gan is None and len(si_zhu) >= 3:
        ri_gan = si_zhu[2][0]
    if nian_zhu is None:
        nian_zhu = si_zhu[0]
    if ri_zhu is None:
        ri_zhu = si_zhu[2]
    result = {
        "吉神": {},
        "凶煞": {},
        "空亡": {},
    }
    tian_yi = check_tian_yi_gui_ren(si_zhu, ri_gan)
    if tian_yi:
        result["吉神"]["天乙贵人"] = [x for x in tian_yi]
    tian_de = check_tian_de_gui_ren(si_zhu)
    if tian_de:
        result["吉神"]["天德贵人"] = [x for x in tian_de]
    yue_de = check_yue_de_gui_ren(si_zhu)
    if yue_de:
        result["吉神"]["月德贵人"] = [x for x in yue_de]
    wen_chang = check_wen_chang(si_zhu, ri_gan)
    if wen_chang:
        result["吉神"]["文昌"] = [x for x in wen_chang]
    lu = check_lu_shen(si_zhu, ri_gan)
    if lu:
        result["吉神"]["禄神"] = [x for x in lu]
    hua_gai = check_hua_gai(si_zhu)
    if hua_gai:
        result["吉神"]["华盖"] = [x for x in hua_gai]
    yi_ma = check_yi_ma(si_zhu)
    if yi_ma:
        result["吉神"]["驿马"] = [x for x in yi_ma]

    yang_ren = check_yang_ren(si_zhu, ri_gan)
    if yang_ren:
        result["凶煞"]["羊刃"] = [x for x in yang_ren]
    xian_chi = check_xian_chi(si_zhu)
    if xian_chi:
        result["凶煞"]["咸池桃花"] = [x for x in xian_chi]
    result["空亡"] = check_kong_wang(ri_zhu, nian_zhu)
    gu_gua = check_gu_gua(si_zhu)
    if gu_gua:
        result["凶煞"]["孤辰寡宿"] = gu_gua
    return result
