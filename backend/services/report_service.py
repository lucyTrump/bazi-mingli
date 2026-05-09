# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Any, Dict, List, Tuple

from backend.core.bazi import get_lunar_month_day_cn, lunar_to_solar
from backend.core.report import build_report, report_to_text
from backend.core.si_zhu_ten_gods import build_si_zhu_shi_shen_bundle

SHI_CHEN_LIST: List[Tuple[str, int, str]] = [
    ("子(23:00-00:59)", 0, "子时"),
    ("丑(01:00-02:59)", 2, "丑时"),
    ("寅(03:00-04:59)", 4, "寅时"),
    ("卯(05:00-06:59)", 6, "卯时"),
    ("辰(07:00-08:59)", 8, "辰时"),
    ("巳(09:00-10:59)", 10, "巳时"),
    ("午(11:00-12:59)", 12, "午时"),
    ("未(13:00-14:59)", 14, "未时"),
    ("申(15:00-16:59)", 16, "申时"),
    ("酉(17:00-18:59)", 18, "酉时"),
    ("戌(19:00-20:59)", 20, "戌时"),
    ("亥(21:00-22:59)", 22, "亥时"),
]


def _build_kwargs_from_request(payload: Dict[str, Any]) -> Dict[str, Any]:
    mode = payload.get("input_mode", "按阳历")
    gender = payload.get("gender", "男")
    use_lunar = bool(payload.get("use_lunar", True))
    current_year = payload.get("current_year")
    if mode == "按阳历":
        solar = payload.get("solar") or {}
        return {
            "year": int(solar.get("year")),
            "month": int(solar.get("month")),
            "day": int(solar.get("day")),
            "hour": int(solar.get("hour")),
            "minute": int(solar.get("minute", 0)),
            "gender": gender,
            "use_lunar": use_lunar,
            "current_year": current_year,
            "lunar_birth_override": None,
        }

    lunar = payload.get("lunar") or {}
    lunar_year = int(lunar.get("year"))
    lunar_month = int(lunar.get("month"))
    lunar_day = int(lunar.get("day"))
    leap_month = bool(lunar.get("leap_month", False))
    shi_label = lunar.get("shi_chen_label") or SHI_CHEN_LIST[5][0]
    match = next((x for x in SHI_CHEN_LIST if x[0] == shi_label), SHI_CHEN_LIST[5])
    use_hour = match[1]
    shi_chen_short = match[2]

    solar_tup = lunar_to_solar(lunar_year, lunar_month, lunar_day, leap_month)
    lunar_birth_override = None
    if solar_tup:
        use_year, use_month, use_day = solar_tup
        lunar_cn = get_lunar_month_day_cn(lunar_year, lunar_month, lunar_day, leap_month)
        if lunar_cn:
            y_cn = lunar_cn.get("年", str(lunar_year))
            m_cn = lunar_cn.get("月", str(lunar_month))
            d_cn = lunar_cn.get("日", str(lunar_day))
            lunar_birth_override = {
                "年": y_cn,
                "月": m_cn,
                "日": d_cn,
                "时辰": shi_chen_short,
                "文本": f"{y_cn}年{m_cn}{d_cn} {shi_chen_short}",
            }
        else:
            lunar_birth_override = {
                "年": str(lunar_year),
                "月": str(lunar_month),
                "日": str(lunar_day),
                "时辰": shi_chen_short,
                "文本": f"{lunar_year}年{lunar_month}月{lunar_day}日 {shi_chen_short}",
            }
    else:
        use_year, use_month, use_day = 1990, 5, 15
        lunar_birth_override = {
            "年": str(lunar_year),
            "月": str(lunar_month),
            "日": str(lunar_day),
            "时辰": shi_chen_short,
            "文本": f"{lunar_year}年{lunar_month}月{lunar_day}日 {shi_chen_short}",
        }

    return {
        "year": use_year,
        "month": use_month,
        "day": use_day,
        "hour": use_hour,
        "minute": 0,
        "gender": gender,
        "use_lunar": use_lunar,
        "current_year": current_year,
        "lunar_birth_override": lunar_birth_override,
    }


def generate_report(payload: Dict[str, Any]) -> Dict[str, Any]:
    kwargs = _build_kwargs_from_request(payload)
    return build_report(**kwargs)


def generate_report_core(payload: Dict[str, Any]) -> Dict[str, Any]:
    """仅返回四柱核心信息，供首页快速展示。"""
    full = generate_report(payload)
    sz = full.get("四柱") or {}
    rz = str(full.get("日主") or "")
    return {
        "四柱": sz,
        "四柱纳音": full.get("四柱纳音") or {},
        "格局": full.get("格局") or full.get("pattern") or "",
        "旺衰": full.get("strength") or "",
        "旺衰得分": full.get("旺衰得分"),
        "用神": full.get("用神") or full.get("usefulGod") or "",
        "八字刑冲合害": full.get("八字刑冲合害") or "",
        "地支刑冲合害破": full.get("地支刑冲合害破") or "",
        "日主": rz,
        "神煞": full.get("神煞", {}),
        "输入": full.get("输入", {}),
        "命宫": full.get("命宫") or "",
        "命宫简述": full.get("命宫简述") or "",
        "大运": full.get("大运") or [],
        "四柱十神": build_si_zhu_shi_shen_bundle(sz, rz),
    }


def generate_report_text(payload: Dict[str, Any]) -> str:
    report = generate_report(payload)
    return report_to_text(report)

