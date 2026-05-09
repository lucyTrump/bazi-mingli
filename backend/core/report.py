# -*- coding: utf-8 -*-
"""
综合报告：汇总四柱、大运、旺衰、格局、用神、神煞、专题预测，输出 JSON/字典
"""

from typing import Dict, Any, List
from datetime import datetime

from .bazi import BaziChart, get_lunar_birth
from . import strength as ST
from . import pattern as P
from . import shensha as S
from . import prediction as PRED
from . import constants as C
from . import luck as LUCK
from .theory_blocks import build_theory_text, theory_dict_for_json
from . import bazi_relations as BZ_REL


def build_report(
    year: int, month: int, day: int,
    hour: int, minute: int = 0,
    gender: str = "男",
    use_lunar: bool = True,
    current_year: int = None,
    lunar_birth_override: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """
    生成完整四柱预测报告（字典），可直接 json.dumps 输出。
    """
    if current_year is None:
        current_year = datetime.now().year
    chart = BaziChart(year, month, day, hour, minute, gender=gender, use_lunar=use_lunar)
    si_zhu = chart.si_zhu
    ri_gan = chart.ri_gan

    strength_level, strength_score = ST.score_strength(ri_gan, si_zhu)
    ge_ju = P.get_ge_ju(ri_gan, chart.yue_zhu, si_zhu)
    yong_shen_desc, yong_shen_strength = P.get_yong_shen(ri_gan, strength_level, si_zhu)
    shensha = S.run_all_shensha(si_zhu, ri_gan, chart.nian_zhu, chart.ri_zhu)
    predictions = PRED.run_all_predictions(si_zhu, ri_gan, strength_level, ge_ju, gender, shensha)

    # 当前大运、流年
    liu_nian = chart.get_liu_nian(current_year)
    age_sui = current_year - year + 1
    current_da_yun = None
    for dy, start, end in chart.da_yun:
        if start <= age_sui <= end:
            current_da_yun = dy
            break
    if not current_da_yun and chart.da_yun:
        current_da_yun = chart.da_yun[0][0]

    # 大运：每步带十神与吉凶评估
    da_yun_list = []
    for g, s, e in chart.da_yun:
        shi_shen = P.get_shi_shen(ri_gan, g[0]) if g else ""
        ji_xiong, jian_shu, xiang_shu = LUCK.da_yun_ji_xiong(
            ri_gan, strength_level, g, si_zhu
        )
        da_yun_list.append({
            "干支": g,
            "起岁": s,
            "止岁": e,
            "十神": shi_shen or "",
            "吉凶": ji_xiong,
            "简述": jian_shu,
            "详述": xiang_shu,
        })

    # 流年吉凶评估
    liu_nian_ji_xiong = LUCK.liu_nian_ji_xiong(
        ri_gan, liu_nian, current_da_yun, strength_level, si_zhu
    )
    # 命宫解读
    ming_gong_jian_shu = LUCK.ming_gong_jian_shu(chart.ming_gong, ri_gan)

    birth_solar_str = f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}"
    if lunar_birth_override:
        lunar_birth = lunar_birth_override
    else:
        lunar_birth = get_lunar_birth(year, month, day, hour)

    report = {
        "输入": {
            "阳历出生": {
                "年": year,
                "月": month,
                "日": day,
                "时": hour,
                "分": minute,
                "文本": birth_solar_str,
            },
            "阴历出生": lunar_birth if lunar_birth else None,
            "性别": gender,
            "是否按节气排盘": bool(use_lunar),
        },
        "baZi": " ".join(si_zhu),
        "四柱": {
            "年柱": si_zhu[0],
            "月柱": si_zhu[1],
            "日柱": si_zhu[2],
            "时柱": si_zhu[3],
        },
        "四柱纳音": {
            "年柱": C.get_na_yin(si_zhu[0]),
            "月柱": C.get_na_yin(si_zhu[1]),
            "日柱": C.get_na_yin(si_zhu[2]),
            "时柱": C.get_na_yin(si_zhu[3]),
        },
        "日主": ri_gan + C.get_wuxing(ri_gan, True),
        "strength": strength_level,
        "旺衰得分": strength_score,
        "pattern": ge_ju,
        "格局": ge_ju,
        "八字刑冲合害": BZ_REL.format_bazi_relations_one_line(si_zhu),
        "地支刑冲合害破": BZ_REL.format_zhi_xing_chong_he_hai_po_one_line(si_zhu),
        "usefulGod": yong_shen_desc,
        "用神": yong_shen_desc,
        "用神强度": yong_shen_strength,
        "大运": da_yun_list,
        "当前大运": current_da_yun,
        "流年": liu_nian,
        "流年吉凶": liu_nian_ji_xiong,
        "小运示例": [{"虚岁": a, "干支": g} for a, g in chart.xiao_yun],
        "胎元": chart.tai_yuan,
        "命宫": chart.ming_gong,
        "命宫简述": ming_gong_jian_shu,
        "神煞": shensha,
        "predictions": predictions,
        "预测": predictions,
    }
    report["命理体系"] = theory_dict_for_json(report)
    report["当前大运逐年分析"] = LUCK.build_current_da_yun_yearly_analysis(
        year,
        current_da_yun or "",
        da_yun_list,
        chart,
        ri_gan,
        strength_level,
        si_zhu,
        current_year,
    )
    report["大运逐年分析"] = LUCK.build_all_da_yun_yearly_analysis(
        year,
        da_yun_list,
        chart,
        ri_gan,
        strength_level,
        si_zhu,
    )
    return report


def report_to_json(report: Dict[str, Any], ensure_ascii: bool = False) -> str:
    """将报告转为 JSON 字符串"""
    import json
    return json.dumps(report, ensure_ascii=ensure_ascii, indent=2)


def report_to_text(report: Dict[str, Any]) -> str:
    """将报告转为可读文本摘要"""
    inp = report.get("输入", {})
    birth = inp.get("阳历出生", {})
    birth_text = birth.get("文本", "")
    lunar_birth = inp.get("阴历出生") or {}
    lunar_text = lunar_birth.get("文本", "")
    gender = inp.get("性别", "")
    use_jieqi = inp.get("是否按节气排盘", None)
    jieqi_text = ""
    if use_jieqi is True:
        jieqi_text = "（按节气）"
    elif use_jieqi is False:
        jieqi_text = "（公历近似）"
    lines = [
        "【阳历出生】" + (birth_text or "—") + ("  【性别】" + gender if gender else ""),
        "【阴历出生】" + (lunar_text if lunar_text else "—"),
        "【四柱】" + report["baZi"],
        "【日主】" + report["日主"],
        "【旺衰】" + report["strength"] + "（得分 " + str(report.get("旺衰得分", "")) + "）",
        "【格局】" + report["pattern"] + ((" " + jieqi_text) if jieqi_text else ""),
        "【用神】" + report["usefulGod"],
        "【胎元】" + report["胎元"],
        "【命宫】" + report["命宫"] + ((" " + report.get("命宫简述", "")) if report.get("命宫简述") else ""),
        "",
        "【命理体系详论】（五行生克、地支关系、神煞、六亲、用神、十二长生、合婚——据《四柱预测学》）",
    ]
    theory_txt = report.get("命理体系", {}).get("全文") or build_theory_text(report)
    for para in theory_txt.split("\n"):
        if para.strip():
            lines.append(para)
    lines.append("")
    lines.append("【大运】（干支 起止岁 十神 吉凶 简述）")
    for x in report["大运"]:
        seg = x["干支"] + " " + str(x["起岁"]) + "-" + str(x["止岁"]) + "岁"
        if x.get("十神"):
            seg += " " + x["十神"]
        seg += " " + x.get("吉凶", "平")
        if x.get("简述"):
            seg += " " + x["简述"]
        lines.append("  " + seg)
    lines.append("")
    lines.append("【大运详批】（依《四柱预测学》论运、财官印食伤及地支冲合害）")
    for x in report["大运"]:
        lines.append(
            "  —— " + x["干支"] + "（" + str(x["起岁"]) + "-" + str(x["止岁"]) + "岁）——"
        )
        for para in (x.get("详述") or "").split("\n"):
            if para.strip():
                lines.append("  " + para.strip())
        lines.append("")
    lines.append("【当前大运】" + str(report.get("当前大运", "")))
    lines.append("【流年】" + str(report.get("流年", "")))
    yn_list = report.get("当前大运逐年分析") or []
    if yn_list:
        lines.append("【当前大运十年·逐年综合分析】")
        for it in yn_list:
            lines.append(
                f"  —— {it.get('公历年')}年（虚岁{it.get('虚岁')}）流年{it.get('流年')} "
                f"[{it.get('吉凶标签')}] {it.get('流年十神', '')} — {it.get('逐年简述', '')}"
            )
            for para in (it.get("综合分析") or "").split("\n"):
                if para.strip():
                    lines.append("    " + para.strip())
            lines.append("")
    if report.get("流年吉凶"):
        lines.append("【流年详批（本年）】")
        for para in report["流年吉凶"].split("\n"):
            if para.strip():
                lines.append("  " + para.strip())
    lines.append("")
    lines.append("【预测摘要】")
    for k, v in report["predictions"].items():
        lines.append("  " + k + "：" + v)
    return "\n".join(lines)
