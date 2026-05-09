# -*- coding: utf-8 -*-
"""
专题预测：父母、婚姻、子女、财运、官运、健康、性格等
依据《四柱预测学》第12-22章及 data/data.json 内容
"""

from typing import List, Dict, Any

from . import constants as C
from . import pattern as P
from . import shensha as S
from . import strength as ST


def _count_shi_shen(ri_gan: str, si_zhu: List[str], shen_name: str) -> int:
    """统计四柱中某十神出现次数（天干+藏干）"""
    count = 0
    for gz in si_zhu:
        if P.get_shi_shen(ri_gan, gz[0]) == shen_name:
            count += 1
        for z in C.get_zang_gan(gz[1]):
            if P.get_shi_shen(ri_gan, z) == shen_name:
                count += 1
                break
    return count


def predict_parents(si_zhu: List[str], ri_gan: str) -> str:
    """父母：年月柱 + 印星"""
    nian_zhu = si_zhu[0]
    yue_zhu = si_zhu[1]
    yin_count = _count_shi_shen(ri_gan, si_zhu, "正印") + _count_shi_shen(ri_gan, si_zhu, "偏印")
    sheng_wo = next((k for k, v in C.WUXING_SHENG.items() if v == C.get_wuxing(ri_gan, True)), None)
    if yin_count >= 2 and sheng_wo and C.get_wuxing(nian_zhu[0], True) == sheng_wo:
        return "印星得力，父母缘厚，可得长辈荫庇。"
    if yin_count == 0:
        return "印星弱或不见，与父母缘较薄，宜自立。"
    return "印星一般，父母关系平和，中年后多孝养。"


def predict_marriage(si_zhu: List[str], ri_gan: str, gender: str, shensha: Dict) -> str:
    """婚姻：日支配偶宫 + 财/官星 + 咸池"""
    ri_zhu = si_zhu[2]
    ri_zhi = ri_zhu[1]
    xian_chi = shensha.get("凶煞", {}).get("咸池桃花", [])
    gu_gua = shensha.get("凶煞", {}).get("孤辰寡宿", {})
    parts = []
    if gender == "男":
        cai = _count_shi_shen(ri_gan, si_zhu, "正财") + _count_shi_shen(ri_gan, si_zhu, "偏财")
        if cai >= 1:
            parts.append("财星透出，妻缘不弱。")
        if xian_chi:
            parts.append("命带桃花，异性缘佳，宜防感情纠葛。")
    else:
        guan = _count_shi_shen(ri_gan, si_zhu, "正官") + _count_shi_shen(ri_gan, si_zhu, "七杀")
        if guan >= 1:
            parts.append("官杀有力，夫缘可得。")
        if xian_chi:
            parts.append("命带桃花，感情丰富，宜慎选良缘。")
    if gu_gua:
        parts.append("孤辰寡宿在命，晚婚或配偶宜远方。")
    # 日支被冲
    for (a, b) in C.ZHI_CHONG:
        if (ri_zhi == a and b in [si_zhu[i][1] for i in range(4)]) or (ri_zhi == b and a in [si_zhu[i][1] for i in range(4)]):
            parts.append("日支逢冲，婚姻宜稳，注意岁运冲合。")
            break
    return " ".join(parts) if parts else "婚姻平顺，宜以和为贵。"


def predict_wealth(si_zhu: List[str], ri_gan: str, strength_level: str) -> str:
    """财运：财星 + 食伤生财 + 身旺任财"""
    cai = _count_shi_shen(ri_gan, si_zhu, "正财") + _count_shi_shen(ri_gan, si_zhu, "偏财")
    shi_shang = _count_shi_shen(ri_gan, si_zhu, "食神") + _count_shi_shen(ri_gan, si_zhu, "伤官")
    if strength_level in ("旺", "极旺", "中和") and cai >= 1:
        if shi_shang >= 1:
            return "身旺财旺，食伤生财，财运中上，宜经商或技艺求财。"
        return "身能任财，正偏财可得，宜稳中求财。"
    if strength_level in ("弱", "极弱") and cai >= 2:
        return "身弱财多，财来财去，宜守成、合伙或借他人之力。"
    return "财运平平，宜勤俭积累，中年后渐稳。"


def predict_career(si_zhu: List[str], ri_gan: str, strength_level: str, shensha: Dict) -> str:
    """官运：官杀 + 印绶 + 贵人"""
    guan = _count_shi_shen(ri_gan, si_zhu, "正官") + _count_shi_shen(ri_gan, si_zhu, "七杀")
    yin = _count_shi_shen(ri_gan, si_zhu, "正印") + _count_shi_shen(ri_gan, si_zhu, "偏印")
    tian_yi = shensha.get("吉神", {}).get("天乙贵人", [])
    if guan >= 1 and yin >= 1 and strength_level in ("旺", "中和", "极旺"):
        if tian_yi:
            return "官印相生，贵人扶助，利于公职、管理或名望。"
        return "官印相生，利于职场晋升、考学。"
    if guan >= 1 and strength_level in ("弱", "极弱"):
        return "身弱官旺，压力大，宜以技艺或副业辅之。"
    return "官运平平，宜凭专业与努力发展。"


def predict_health(si_zhu: List[str], ri_gan: str, shensha: Dict) -> str:
    """健康：五行失衡 + 羊刃 + 日干五行对应脏腑"""
    ri_wx = C.get_wuxing(ri_gan, True)
    yang_ren = shensha.get("凶煞", {}).get("羊刃", [])
    body = {"木": "肝胆、筋骨", "火": "心、眼目", "土": "脾胃", "金": "肺、呼吸", "水": "肾、泌尿"}
    part = body.get(ri_wx, "体质")
    if yang_ren:
        return f"命带羊刃，注意外伤与手术；平日注意{part}保养。"
    ke_wo = C.wuxing_ke(ri_wx)
    count_ke = sum(1 for gz in si_zhu for z in C.get_zang_gan(gz[1]) if C.get_wuxing(z, True) == ke_wo)
    if count_ke >= 2:
        return f"克身稍重，宜注意{part}及情绪调节。"
    return f"体质尚可，宜规律作息，注意{part}养护。"


def predict_personality(si_zhu: List[str], ri_gan: str, ge_ju: str) -> str:
    """性格：五行 + 十神组合"""
    ri_wx = C.get_wuxing(ri_gan, True)
    wx_char = {"木": "仁", "火": "礼", "土": "信", "金": "义", "水": "智"}
    base = wx_char.get(ri_wx, "中正")
    shang = _count_shi_shen(ri_gan, si_zhu, "伤官")
    guan = _count_shi_shen(ri_gan, si_zhu, "正官")
    if shang >= 1:
        return f"日主{ri_wx}，带伤官，聪明多才，心高气傲，宜修心养性。"
    if guan >= 1:
        return f"日主{ri_wx}，带正官，守规矩、重名誉，行事端正。"
    return f"日主{ri_wx}，主{base}，性格中和，待人随和。"


def predict_children(si_zhu: List[str], ri_gan: str) -> str:
    """子女：时柱 + 食伤"""
    shi_shang = _count_shi_shen(ri_gan, si_zhu, "食神") + _count_shi_shen(ri_gan, si_zhu, "伤官")
    shi_zhu = si_zhu[3]
    kong_wang = C.get_kong_wang(si_zhu[2])
    if shi_shang >= 1 and shi_zhu[1] not in kong_wang:
        return "食伤有力，子女缘佳，子女聪明可期。"
    if shi_shang == 0:
        return "食伤不显，子女缘较晚或较少，宜珍惜。"
    return "子女缘一般，宜注重教育与陪伴。"


def run_all_predictions(
    si_zhu: List[str],
    ri_gan: str,
    strength_level: str,
    ge_ju: str,
    gender: str,
    shensha: Dict,
) -> Dict[str, str]:
    """运行全部专题预测"""
    return {
        "父母": predict_parents(si_zhu, ri_gan),
        "婚姻": predict_marriage(si_zhu, ri_gan, gender, shensha),
        "财运": predict_wealth(si_zhu, ri_gan, strength_level),
        "官运": predict_career(si_zhu, ri_gan, strength_level, shensha),
        "健康": predict_health(si_zhu, ri_gan, shensha),
        "性格": predict_personality(si_zhu, ri_gan, ge_ju),
        "子女": predict_children(si_zhu, ri_gan),
    }
