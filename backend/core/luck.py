# -*- coding: utf-8 -*-
"""
大运、流年吉凶祸福评估（详述版）
依据《四柱预测学》第七章论运、第四章地支刑冲害合、第十八章财运、第十九章官运、
第二十章功名、第二十一章病伤凶灾及附录岁运并临等例。
"""

from typing import List, Tuple, Optional

from . import pattern as P
from . import constants as C


XI_YONG_WHEN_WANG = {"正官", "七杀", "食神", "伤官", "正财", "偏财"}
XI_YONG_WHEN_WEAK = {"正印", "偏印", "比肩", "劫财"}
JI_WHEN_WANG = {"正印", "偏印", "比肩", "劫财"}
JI_WHEN_WEAK = {"正官", "七杀", "食神", "伤官", "正财", "偏财"}

ZHU_NAMES = ["年柱", "月柱", "日柱", "时柱"]
ZHU_YI_XIANG = {
    "年柱": "祖上、父母宫、早年根基",
    "月柱": "父母兄弟、青年、事业环境",
    "日柱": "自身与配偶宫、中年核心",
    "时柱": "子女、晚年、下属与结果",
}


def _chong(a: str, b: str) -> bool:
    for x, y in C.ZHI_CHONG:
        if (a == x and b == y) or (a == y and b == x):
            return True
    return False


def _hai(a: str, b: str) -> bool:
    for x, y in C.ZHI_HAI:
        if (a == x and b == y) or (a == y and b == x):
            return True
    return False


def _liu_he(a: str, b: str) -> bool:
    he = [("子", "丑"), ("寅", "亥"), ("卯", "戌"), ("辰", "酉"), ("巳", "申"), ("午", "未")]
    for x, y in he:
        if (a == x and b == y) or (a == y and b == x):
            return True
    return False


def _tian_ke(g1: str, g2: str) -> bool:
    """g1 是否克 g2（五行）"""
    w1, w2 = C.get_wuxing(g1, True), C.get_wuxing(g2, True)
    return C.wuxing_ke(w1) == w2


def _tian_sheng(g1: str, g2: str) -> bool:
    w1, w2 = C.get_wuxing(g1, True), C.get_wuxing(g2, True)
    return C.wuxing_sheng(w1) == w2


# 十神在大运中的象义（综合书中财官印食伤比劫各章）
SHI_SHEN_DA_YUN = {
    "正官": "官星主名分、规矩、公职与上司缘；行正官运多宜守正求进、考学升迁，女命亦主夫星得力之象。",
    "七杀": "七杀主威权与压力，行此运宜以印化杀或食伤制杀，防小人、伤灾与过刚招祸。",
    "正印": "印星主文书、贵人、庇护；行印运利读书进修、长辈提携，身旺者反嫌滞重。",
    "偏印": "偏印主偏门技艺与思虑，行枭运宜专一所长，防枭神夺食、多疑孤僻。",
    "食神": "食神主口福、才华、子女缘；行食神运多平顺生财，宜技艺生财、修身养性。",
    "伤官": "伤官主表达与变革；行伤官运利创意突破，伤官见官之年须防口舌官非。",
    "正财": "正财主固定收入与妻财；行正财运宜勤俭蓄财，男命亦主妻缘与家庭财。",
    "偏财": "偏财主流动财、投资与交际；行偏财运宜把握商机，亦防投机过贪。",
    "比肩": "比肩主同辈与自立；行比劫运宜合作亦防争财分利、竞争加剧。",
    "劫财": "劫财主争夺与破耗；行劫财运宜守不宜进，防合伙纠纷与意外支出。",
}


def da_yun_ji_xiong(
    ri_gan: str,
    strength_level: str,
    da_yun_ganzhi: str,
    si_zhu: Optional[List[str]] = None,
) -> Tuple[str, str, str]:
    """
    大运吉凶与详述。
    返回 (吉凶等级, 简述, 详述)。
    """
    if not da_yun_ganzhi or len(da_yun_ganzhi) < 2:
        return "平", "", "大运信息不足。"
    da_yun_gan, da_yun_zhi = da_yun_ganzhi[0], da_yun_ganzhi[1]
    shi_shen = P.get_shi_shen(ri_gan, da_yun_gan)
    if not shi_shen:
        return "平", "", "大运十神不明，宜结合四柱综合看。"

    # 吉凶与一句总断
    if strength_level in ("极旺", "旺"):
        if shi_shen in XI_YONG_WHEN_WANG:
            ji = "吉"
            zong = "身旺行克泄耗之运，用神得力，十年基调多主进取有成，利事业财名。"
        elif shi_shen in JI_WHEN_WANG:
            ji = "凶"
            zong = "身旺再行印比，忌神加重，十年易有阻滞、破财或竞争，宜守成修身。"
        else:
            ji = "平"
            zong = "身旺运中十神平和，吉凶参半，宜因势利导。"
    elif strength_level in ("弱", "极弱"):
        if shi_shen in XI_YONG_WHEN_WEAK:
            ji = "吉"
            zong = "身弱行生扶之运，得印比扶助，十年多主贵人、进修与身体渐旺。"
        elif shi_shen in JI_WHEN_WEAK:
            ji = "凶"
            zong = "身弱再行克泄耗，压力倍增，十年宜静养、避争，防健康与财耗。"
        else:
            ji = "平"
            zong = "身弱运中平和，宜小步积累。"
    else:
        ji = "吉" if shi_shen in ("正官", "正印", "食神", "正财") else "平"
        if shi_shen in ("七杀", "伤官", "劫财", "偏印"):
            ji = "平"
        zong = "日干中和，此运以扶抑调候为主，十年宜稳中求进。"

    parts = [zong]
    parts.append("【大运十神】" + shi_shen + "：" + SHI_SHEN_DA_YUN.get(shi_shen, ""))

    if si_zhu and len(si_zhu) >= 4:
        chong_names = []
        he_names = []
        hai_names = []
        for i, zhu in enumerate(si_zhu):
            if len(zhu) < 2:
                continue
            z = zhu[1]
            zn = ZHU_NAMES[i]
            if _chong(da_yun_zhi, z):
                chong_names.append(zn)
            if _liu_he(da_yun_zhi, z):
                he_names.append(zn)
            if _hai(da_yun_zhi, z):
                hai_names.append(zn)
        if chong_names:
            parts.append(
                "【地支冲】大运冲"
                + "、".join(chong_names)
                + "，主该十年内祖上、父母、自身配偶或子女宫所主人事易有变动、分离或环境转折。"
            )
        if he_names:
            parts.append(
                "【地支合】大运与"
                + "、".join(he_names)
                + "六合，主该限内有人和、合作、姻缘或贵人牵线之象。"
            )
        if hai_names:
            parts.append(
                "【地支害】大运害"
                + "、".join(hai_names)
                + "，防暗耗、小人纠缠或慢性健康之扰。"
            )

    parts.append(
        "【书理】大运为十年之纲，流年为岁君之应；大运吉则流年易吉，大运凶则流年多艰，须岁运并看。"
    )
    xiang = "\n".join(parts)
    jian = zong[:80] + ("…" if len(zong) > 80 else "")
    return ji, jian, xiang


def liu_nian_ji_xiong(
    ri_gan: str,
    liu_nian_ganzhi: str,
    current_da_yun: str,
    strength_level: str,
    si_zhu: List[str],
) -> str:
    """
    流年吉凶详述（多段）。
    依据第七章第四节、岁运并临例、流年与四柱及大运关系。
    """
    if not liu_nian_ganzhi or len(liu_nian_ganzhi) < 2:
        return "流年干支不全，宜持重以待。"

    ln_gan, ln_zhi = liu_nian_ganzhi[0], liu_nian_ganzhi[1]
    ri_zhi = si_zhu[2][1] if len(si_zhu) > 2 else ""
    sections = []

    sections.append(
        "【岁运总纲】书中论：大运为主导、流年为触发；吉运遇吉年则事易成，凶运遇凶年则祸易显，须二者合参。"
    )

    if current_da_yun and len(current_da_yun) >= 2:
        dy_gan, dy_zhi = current_da_yun[0], current_da_yun[1]
        if liu_nian_ganzhi == current_da_yun:
            sections.append(
                "【岁运并临】流年与大运干支完全相同，主该年气场叠加、事变集中；书中举毛泽东造遇丙辰大运与丙辰流年为例，多主生死寿夭或人生大转折，须结合日干旺衰与用神，不可一见即断凶，亦有寿终正寝之应。"
            )
        if _chong(ln_zhi, dy_zhi):
            sections.append(
                "【岁运地支相冲】流年冲大运地支，主环境、事业或居所大动，宜主动求变以应象，被动则多波折。"
            )
        if _tian_ke(ln_gan, dy_gan):
            sections.append("【岁运天干相克】流年干克大运干，该年易有上级、政策或外在压力制约当前运程。")
        if _tian_sheng(dy_gan, ln_gan):
            sections.append("【岁运天干相生】大运生流年，前运铺垫利于本年发挥。")

    shi_shen = P.get_shi_shen(ri_gan, ln_gan)
    if shi_shen:
        if strength_level in ("极旺", "旺"):
            if shi_shen in XI_YONG_WHEN_WANG:
                sections.append(
                    f"【流年天干·十神】本年天干为{shi_shen}，于身旺命为喜用，利求财、事业拓展与展现才干；书中论流年天干生我助我为吉（须身旺能任）。"
                )
            elif shi_shen in JI_WHEN_WANG:
                sections.append(
                    f"【流年天干·十神】本年天干为{shi_shen}，于身旺命为忌，防破财、口舌、同辈争竞；克我泄我之年多劳。"
                )
        elif strength_level in ("弱", "极弱"):
            if shi_shen in XI_YONG_WHEN_WEAK:
                sections.append(
                    f"【流年天干·十神】本年天干为{shi_shen}，于身弱命为喜用，多得生扶，利贵人、学业与身体恢复。"
                )
            elif shi_shen in JI_WHEN_WEAK:
                sections.append(
                    f"【流年天干·十神】本年天干为{shi_shen}，于身弱命为忌，压力与健康宜慎，宜退守不宜冒进。"
                )
        else:
            sections.append(
                f"【流年天干·十神】本年{shi_shen}，日干中和之年宜顺势，见财官则谋事，见印比则养德。"
            )

    # 流年地支与四柱
    for i, zhu in enumerate(si_zhu):
        if len(zhu) < 2:
            continue
        z = zhu[1]
        zn = ZHU_NAMES[i]
        if _chong(ln_zhi, z):
            if zn == "日柱":
                sections.append(
                    "【流年冲日支】日支为配偶宫，流年冲动，主感情、婚姻或自身根基有变，书中论离婚再婚多应冲合配偶宫之年。"
                )
            else:
                sections.append(
                    f"【流年冲{zn}】冲动{ZHU_YI_XIANG[zn]}，该年相关人事多动，宜防冲突与意外变动。"
                )
        if _liu_he(ln_zhi, z):
            sections.append(f"【流年合{zn}】主该宫所代表的人事有和合、喜庆或牵绊之象。")
        if _hai(ln_zhi, z):
            sections.append(f"【流年害{zn}】暗害之象，防小人、暗损或慢性疾患。")

    # 流年神煞（日干查）
    gui_zhi = C.TIAN_YI_GUI_REN.get(ri_gan, [])
    if ln_zhi in gui_zhi:
        sections.append("【流年神煞】流年地支逢天乙贵人，主逢凶化吉、得人扶助，遇事可寻贵人。")
    if ln_zhi == C.WEN_CHANG.get(ri_gan):
        sections.append("【流年神煞】流年逢文昌，利考试、文书与声名。")
    yang_ren = C.YANG_REN.get(ri_gan)
    if yang_ren and ln_zhi == yang_ren:
        sections.append(
            "【流年神煞】流年逢羊刃，书中论羊刃冲克岁君多有凶灾，宜慎刀伤、手术与冲动行事。"
        )

    if len(sections) <= 1:
        sections.append("【流年平顺】本年四柱与流年无显著冲刑，宜守成、稳中求进，细节仍看大运喜忌。")

    sections.append(
        "【书理小结】流年须看：天干与日干生克（生扶为吉、克泄视旺衰）、地支与四柱冲合刑害、流年与大运生克及神煞；凶年宜谨慎，吉年宜进取。"
    )
    return "\n".join(sections)


def liu_nian_year_tag(
    ri_gan: str,
    strength_level: str,
    liu_nian_ganzhi: str,
    current_da_yun: str,
    si_zhu: List[str],
) -> Tuple[str, str]:
    """
    单年流年相对吉凶标签 + 一句话综述（用于大运十年逐年高亮展示）。
    返回 (标签, 简述)；标签：吉 / 凶 / 平 / 慎（岁运并临）。
    """
    if not liu_nian_ganzhi or len(liu_nian_ganzhi) < 2:
        return "平", "流年干支不全。"
    ln_gan, ln_zhi = liu_nian_ganzhi[0], liu_nian_ganzhi[1]
    ri_zhi = si_zhu[2][1] if len(si_zhu) > 2 else ""
    shi_shen = P.get_shi_shen(ri_gan, ln_gan) or ""

    if current_da_yun and len(current_da_yun) >= 2 and liu_nian_ganzhi == current_da_yun:
        return (
            "慎",
            "岁运并临：流年与大运干支相同，书中论主事变集中，须结合旺衰用神，宜重大决策谨慎、身心调养。",
        )

    score = 0
    if strength_level in ("极旺", "旺"):
        if shi_shen in XI_YONG_WHEN_WANG:
            score += 2
        elif shi_shen in JI_WHEN_WANG:
            score -= 2
    elif strength_level in ("弱", "极弱"):
        if shi_shen in XI_YONG_WHEN_WEAK:
            score += 2
        elif shi_shen in JI_WHEN_WEAK:
            score -= 2
    else:
        if shi_shen in ("正官", "正印", "食神", "正财"):
            score += 1
        elif shi_shen in ("七杀", "伤官", "劫财", "偏印"):
            score -= 1

    if ri_zhi and _chong(ln_zhi, ri_zhi):
        score -= 2
    yr = C.YANG_REN.get(ri_gan)
    if yr and ln_zhi == yr:
        score -= 1
    gui = C.TIAN_YI_GUI_REN.get(ri_gan, [])
    if ln_zhi in gui:
        score += 1
    if ln_zhi == C.WEN_CHANG.get(ri_gan):
        score += 1

    if current_da_yun and len(current_da_yun) >= 2:
        if _chong(ln_zhi, current_da_yun[1]):
            score -= 1

    if score >= 2:
        brief = (
            f"流年{liu_nian_ganzhi}（天干{shi_shen}）多顺势，与身旺衰相配，利谋事进取。"
            if shi_shen
            else f"流年{liu_nian_ganzhi}气场较顺。"
        )
        return "吉", brief
    if score <= -2:
        brief = (
            f"流年{liu_nian_ganzhi}（天干{shi_shen}）压力或耗泄偏重，宜守不宜攻。"
            if shi_shen
            else f"流年{liu_nian_ganzhi}宜谨慎。"
        )
        return "凶", brief
    brief = (
        f"流年{liu_nian_ganzhi}（{shi_shen or '十神'}）吉凶参半，宜稳中求进。"
        if shi_shen
        else f"流年{liu_nian_ganzhi}平平，随运而为。"
    )
    return "平", brief


def build_current_da_yun_yearly_analysis(
    birth_year: int,
    current_da_yun_gz: str,
    da_yun_list: list,
    chart,  # BaziChart
    ri_gan: str,
    strength_level: str,
    si_zhu: List[str],
    highlight_calendar_year: int,
) -> list:
    """
    当前大运区间内每一年：公历年、虚岁、流年干支、吉凶标签、简述、流年详批全文。
    """
    age_sui = max(1, highlight_calendar_year - birth_year + 1)
    step = None
    if current_da_yun_gz:
        for item in da_yun_list:
            if (item.get("干支") or "") == current_da_yun_gz:
                step = item
                break
    if not step and da_yun_list:
        for item in da_yun_list:
            s, e = int(item.get("起岁", 0)), int(item.get("止岁", 0))
            if s <= age_sui <= e:
                step = item
                break
    if not step:
        return []

    out = []
    s_age, e_age = int(step["起岁"]), int(step["止岁"])
    dy_gz = step.get("干支") or current_da_yun_gz or ""

    for sui in range(s_age, e_age + 1):
        cal_y = birth_year + sui - 1
        ln = chart.get_liu_nian(cal_y)
        tag, brief = liu_nian_year_tag(ri_gan, strength_level, ln, dy_gz, si_zhu)
        xiang = liu_nian_ji_xiong(ri_gan, ln, dy_gz, strength_level, si_zhu)
        ln_shi = P.get_shi_shen(ri_gan, ln[0]) if ln else ""
        out.append(
            {
                "公历年": cal_y,
                "虚岁": sui,
                "流年": ln,
                "流年十神": ln_shi or "",
                "吉凶标签": tag,
                "逐年简述": brief,
                "综合分析": xiang,
            }
        )
    return out


def build_all_da_yun_yearly_analysis(
    birth_year: int,
    da_yun_list: list,
    chart,  # BaziChart
    ri_gan: str,
    strength_level: str,
    si_zhu: List[str],
) -> dict:
    """
    全部大运逐年分析：key=大运干支，value=该步 10 年逐年列表。
    """
    out = {}
    if not isinstance(da_yun_list, list):
        return out

    for step in da_yun_list:
        if not isinstance(step, dict):
            continue
        dy_gz = str(step.get("干支") or "").strip()
        if not dy_gz:
            continue
        try:
            s_age = int(step.get("起岁", 0))
            e_age = int(step.get("止岁", 0))
        except Exception:
            continue
        if s_age <= 0 or e_age < s_age:
            continue

        years = []
        for sui in range(s_age, e_age + 1):
            cal_y = birth_year + sui - 1
            ln = chart.get_liu_nian(cal_y)
            tag, brief = liu_nian_year_tag(ri_gan, strength_level, ln, dy_gz, si_zhu)
            xiang = liu_nian_ji_xiong(ri_gan, ln, dy_gz, strength_level, si_zhu)
            ln_shi = P.get_shi_shen(ri_gan, ln[0]) if ln else ""
            years.append(
                {
                    "公历年": cal_y,
                    "虚岁": sui,
                    "流年": ln,
                    "流年十神": ln_shi or "",
                    "吉凶标签": tag,
                    "逐年简述": brief,
                    "综合分析": xiang,
                }
            )
        out[dy_gz] = years
    return out


def ming_gong_jian_shu(ming_gong_ganzhi: str, ri_gan: str) -> str:
    if not ming_gong_ganzhi or len(ming_gong_ganzhi) < 2:
        return ""
    mg_gan = ming_gong_ganzhi[0]
    shi_shen = P.get_shi_shen(ri_gan, mg_gan)
    if not shi_shen:
        return "命宫主一生格局与性格，可参看命宫干支与日主五行。"
    if shi_shen in ("正印", "偏印"):
        return "命宫带印，主智慧、贵人、安稳，利学业与名誉。"
    if shi_shen in ("正官", "七杀"):
        return "命宫带官杀，主事业心强、有担当，宜公职或管理。"
    if shi_shen in ("食神", "伤官"):
        return "命宫带食伤，主才华、表达，利技艺与创意。"
    if shi_shen in ("正财", "偏财"):
        return "命宫带财，主务实、重利，利经商理财。"
    if shi_shen in ("比肩", "劫财"):
        return "命宫带比劫，主自立、竞争，宜合伙或单干。"
    return "命宫主一生格局与性格，宜结合四柱综合参断。"
