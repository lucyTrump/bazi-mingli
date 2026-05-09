# -*- coding: utf-8 -*-
"""
依据《四柱预测学》data/data.json 提炼：五行生克、地支关系、神煞、六亲、用神、十二长生、合婚等体系说明，
并结合本命四柱生成个性化补充文本。
"""

from typing import Dict, Any, List, Tuple

from . import constants as C
from . import pattern as P

# 十二长生名序（阳干顺行、阴干逆行）
CS_NAMES = ["长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养"]
# 阳干长生起点
YANG_CS_START = {"甲": "亥", "丙": "寅", "戊": "寅", "庚": "巳", "壬": "申"}
# 阴干长生起点
YIN_CS_START = {"乙": "午", "丁": "酉", "己": "酉", "辛": "子", "癸": "卯"}


def _changsheng_for_gan_zhi(gan: str, zhi: str) -> str:
    if gan not in C.TIAN_GAN or zhi not in C.DI_ZHI:
        return ""
    zi = C.DI_ZHI.index(zhi)
    if C.is_yang_gan(gan):
        start = YANG_CS_START.get(gan)
        if not start:
            return ""
        si = C.DI_ZHI.index(start)
        step = (zi - si) % 12
        return CS_NAMES[step]
    start = YIN_CS_START.get(gan)
    if not start:
        return ""
    si = C.DI_ZHI.index(start)
    step = (si - zi) % 12
    return CS_NAMES[step]


def _count_wuxing_in_si_zhu(si_zhu: List[str]) -> Dict[str, int]:
    """与第二章阴阳五行、四柱模块计数同一套基数（constants.count_wuxing_yinyang_si_zhu_chapter2）。"""
    wx, _, _ = C.count_wuxing_yinyang_si_zhu_chapter2(si_zhu)
    return dict(wx)


def _collect_zhi_relations(si_zhu: List[str]) -> List[str]:
    """四柱内部地支冲合害刑（简化：六冲六害六合；自刑辰午酉亥）"""
    zhis = [gz[1] for gz in si_zhu if len(gz) >= 2]
    names = ["年支", "月支", "日支", "时支"]
    out = []
    for i in range(4):
        for j in range(i + 1, 4):
            a, b = zhis[i], zhis[j]
            for x, y in C.ZHI_CHONG:
                if (a == x and b == y) or (a == y and b == x):
                    out.append(f"{names[i]}与{names[j]}相冲（{a}{b}），主变动、分离之象，日支被冲尤重配偶宫。")
            for x, y in C.ZHI_HAI:
                if (a == x and b == y) or (a == y and b == x):
                    out.append(f"{names[i]}与{names[j]}相害，主暗耗、小人。")
            he = [("子", "丑"), ("寅", "亥"), ("卯", "戌"), ("辰", "酉"), ("巳", "申"), ("午", "未")]
            for x, y in he:
                if (a == x and b == y) or (a == y and b == x):
                    out.append(f"{names[i]}与{names[j]}六合，主人和、合作或姻缘牵引。")
            if a == b and a in ("辰", "午", "酉", "亥"):
                out.append(f"{names[i]}与{names[j]}自刑，宜防纠结、官非或自伤。")
    return out


def _liuqin_in_chart(ri_gan: str, si_zhu: List[str], gender: str) -> List[str]:
    """六亲：印父母、比劫手足、食伤子女、男命财妻、女命官夫"""
    lines = []
    tgs = [gz[0] for gz in si_zhu if len(gz) >= 1]
    for i, tg in enumerate(tgs):
        s = P.get_shi_shen(ri_gan, tg)
        zhu = ["年", "月", "日", "时"][i]
        lines.append(f"  {zhu}干{tg}→{s}")
    if gender == "男":
        lines.append("  男命：正财为妻、偏财为偏缘；正官七杀为子女缘（或事业压力）。")
    else:
        lines.append("  女命：正官为夫、七杀为偏夫；食伤为子女。")
    lines.append("  书中论：年柱父母祖上，月柱父母兄弟，日柱自身配偶，时柱子女晚年。")
    return lines


def _hunpei_hint(si_zhu: List[str], gender: str) -> List[str]:
    """合婚原理 + 本命日支方位"""
    ri_zhi = si_zhu[2][1] if len(si_zhu) > 2 else ""
    fx = {"寅": "东方", "卯": "东方", "巳": "南方", "午": "南方", "申": "西方", "酉": "西方", "亥": "北方", "子": "北方"}
    fx.update({k: "四隅/中央" for k in ("辰", "戌", "丑", "未")})
    lines = [
        "配婚以年柱相合、相生、五行互补为佳；年柱冲克刑害为忌（原书有男女配婚年表）。",
        "日支为配偶宫，宫稳星明则婚姻较顺；宫冲星伤则宜晚婚或慎择。",
    ]
    if ri_zhi:
        lines.append(f"按书中「配偶方向」：日支{ri_zhi}，可参考{fx.get(ri_zhi, '方位')}象类配偶出生地或缘分方位。")
    return lines


def build_theory_text(report: Dict[str, Any]) -> str:
    """生成完整「命理体系」文本块。"""
    si_zhu = [report["四柱"][k] for k in ("年柱", "月柱", "日柱", "时柱")]
    ri_gan = si_zhu[2][0] if len(si_zhu) > 2 else ""
    gender = report.get("输入", {}).get("性别", "男")
    shensha = report.get("神煞", {})
    strength = report.get("strength", "")
    yong = report.get("用神", "")
    ge = report.get("格局", "")

    lines: List[str] = []

    # 一、五行生克
    lines.append("【一、五行生克系统】（据第二章阴阳五行）")
    lines.append("  相生：木生火，火生土，土生金，金生水，水生木。相克：木克土，土克水，水克火，火克金，金克木。")
    lines.append("  相乘为克之太过，相侮为反克。四柱以五行流通为吉，偏枯冲克为凶；身旺宜泄耗，身弱宜生扶。")
    wx_cnt = _count_wuxing_in_si_zhu(si_zhu)
    lines.append(
        f"  本命干支及藏干五行计数：木{wx_cnt['木']} 火{wx_cnt['火']} 土{wx_cnt['土']} 金{wx_cnt['金']} 水{wx_cnt['水']}"
        f"（基数：每柱天干1、地支1、各藏干各1，与四柱界面累计一致）。"
    )
    lines.append("")

    # 二、地支关系
    lines.append("【二、地支关系系统】（据第四章地支）")
    lines.append("  六合：子丑、寅亥、卯戌、辰酉、巳申、午未——主亲密、合作、婚姻。六冲：子午、丑未、寅申、卯酉、辰戌、巳亥——主变动、分离。六害：子未、丑午、寅巳、卯辰、申亥、酉戌——主暗害。刑：子卯无恩，寅巳申持势，丑未戌无礼，辰午酉亥自刑——主刑伤官非。")
    zr = _collect_zhi_relations(si_zhu)
    if zr:
        lines.append("  本命四柱地支关系：")
        for s in zr[:12]:
            lines.append("  · " + s)
    else:
        lines.append("  本命四柱地支无显著六冲六害六合（或重复已略）。")
    lines.append("")

    # 三、神煞
    lines.append("【三、神煞系统】（据第九、十章及第七章流年神煞）")
    lines.append("  吉神例：天乙贵人主逢凶化吉；天德、月德主化凶增福；文昌主文考；禄神主俸禄；华盖主艺文宗教；驿马主迁动。")
    lines.append("  凶煞例：羊刃主刚暴伤灾；咸池主桃花；空亡主虚浮；孤辰寡宿主孤独；须结合格局用神，不可一见即断凶。")
    def _fmt_shensha_entry(x):
        if isinstance(x, dict) and x.get("柱"):
            z = x["柱"]
            w = x.get("位")
            return f"{z}（{w}）" if w else str(z)
        return str(x)

    def _fmt(v):
        if isinstance(v, list):
            return "、".join(_fmt_shensha_entry(x) for x in v)
        if isinstance(v, dict):
            return "；".join(f"{a}={b}" for a, b in v.items())
        return str(v)

    ji = shensha.get("吉神", {})
    xiong = shensha.get("凶煞", {})
    if ji:
        for k, v in ji.items():
            lines.append(f"  吉·{k}：{_fmt(v)}")
    if xiong:
        for k, v in xiong.items():
            lines.append(f"  凶·{k}：{_fmt(v)}")
    kw = shensha.get("空亡", {})
    if kw:
        lines.append(
            f"  空亡：旬空{_fmt(kw.get('空亡地支', []))}；命局逢空{_fmt(kw.get('命局逢空', []))}"
        )
    lines.append("")

    # 四、六亲
    lines.append("【四、六亲系统】（据第十一、十二、十四、十五、十六章）")
    lines.append("  正印偏印看父母印星；比劫看手足；日支配偶宫；男命财为妻，女命官为夫；食伤看子女。")
    lines.extend(_liuqin_in_chart(ri_gan, si_zhu, gender))
    lines.append("")

    # 五、用神
    lines.append("【五、用神系统】（据第十一章）")
    lines.append("  取用神：①调候为先（冬水夏火等）；②扶抑次之（身旺抑、身弱扶）；③通关制化从势为辅。")
    lines.append(f"  本命格局：{ge}；日干旺衰：{strength}；喜用方向：{yong}；用神有力则一生较顺，用神受伤则多波折。")
    lines.append("")

    # 六、十二长生
    lines.append("【六、日干十二长生表】（据第五章生旺死绝）")
    lines.append("  长生、沐浴、冠带、临官、帝旺、衰、病、死、墓、绝、胎、养——示日干在地支各宫气数。")
    zhu_names = ["年支", "月支", "日支", "时支"]
    for i, gz in enumerate(si_zhu):
        if len(gz) < 2:
            continue
        z = gz[1]
        cs = _changsheng_for_gan_zhi(ri_gan, z)
        lines.append(f"  日干{ri_gan}在{zhu_names[i]}（{z}）：{cs}")
    lines.append("")

    # 七、合婚
    lines.append("【七、合婚与配偶象】（据第十五章）")
    lines.extend("  " + x for x in _hunpei_hint(si_zhu, gender))

    return "\n".join(lines)


def theory_dict_for_json(report: Dict[str, Any]) -> Dict[str, str]:
    """分项字典，便于 JSON。"""
    full = build_theory_text(report)
    return {
        "全文": full,
        "五行生克系统": "相生相克相乘相侮；干支配属；本命五行分布见全文。",
        "地支关系系统": "六合六冲六害三刑自刑；本命地支互动见全文。",
        "神煞系统": "吉神凶煞查法与命局所临见全文及神煞字段。",
        "六亲系统": "年月日时宫与十神对应父母兄弟配偶子女见全文。",
        "用神系统": "调候扶抑通关从势；本命格局用神见全文。",
        "十二长生": "日干在四柱地支十二宫见全文。",
        "合婚系统": "年柱配婚原则与配偶宫方向见全文。",
    }
