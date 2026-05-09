# -*- coding: utf-8 -*-
"""
由四柱 + 公历出生年，在当年逐日逐时枚举，反推可能的公历出生时刻（及阴历展示）。
与排盘一致：use_lunar=True 时走 lunar_python 节气八字；否则走公历近似算法。
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple

from . import constants as C
from .bazi import HAS_LUNAR, get_lunar_birth, get_si_zhu


def is_valid_ganzhi_pillar(gz: str) -> bool:
    s = (gz or "").strip()
    return len(s) == 2 and s in C.JIA_ZI_LIST


def reverse_si_zhu_in_solar_years(
    solar_years: List[int],
    year_pillar: str,
    month_pillar: str,
    day_pillar: str,
    hour_pillar: str,
    *,
    use_lunar: bool = True,
) -> Tuple[List[Dict[str, Any]], Optional[str]]:
    """
    在给定的一个或多个公历年内查找与四柱完全一致的公历时刻（整点小时，分=0）。

    入参非法或无法按节气计算时抛出 ValueError。
    有结果时第二项为 None；无结果时第二项为面向用户的提示文案。
    """
    if use_lunar and not HAS_LUNAR:
        raise ValueError("当前环境未安装 lunar_python，无法按节气排盘反推；请取消「按节气排盘」后重试。")

    y_zhu = (year_pillar or "").strip()
    m_zhu = (month_pillar or "").strip()
    d_zhu = (day_pillar or "").strip()
    h_zhu = (hour_pillar or "").strip()

    for label, gz in (("年柱", y_zhu), ("月柱", m_zhu), ("日柱", d_zhu), ("时柱", h_zhu)):
        if not is_valid_ganzhi_pillar(gz):
            raise ValueError(f"{label}「{gz}」不是有效的干支（须为六十甲子之一）。")

    target = [y_zhu, m_zhu, d_zhu, h_zhu]
    matches: List[Dict[str, Any]] = []

    for solar_year in solar_years:
        if solar_year < 1 or solar_year > 3000:
            continue
        try:
            start = date(solar_year, 1, 1)
            end = date(solar_year, 12, 31)
        except ValueError:
            continue
        d = start
        while d <= end:
            for hour in range(24):
                si = get_si_zhu(d.year, d.month, d.day, hour, 0, use_lunar=use_lunar)
                if len(si) != 4:
                    continue
                if si != target:
                    continue
                lunar = get_lunar_birth(d.year, d.month, d.day, hour)
                text = f"{d.year:04d}-{d.month:02d}-{d.day:02d} {hour:02d}:00"
                matches.append(
                    {
                        "solarYear": d.year,
                        "solarMonth": d.month,
                        "solarDay": d.day,
                        "solarHour": hour,
                        "solarMinute": 0,
                        "solarText": text,
                        "lunar": lunar if isinstance(lunar, dict) else {},
                        "四柱": {
                            "年柱": si[0],
                            "月柱": si[1],
                            "日柱": si[2],
                            "时柱": si[3],
                        },
                    }
                )
            d += timedelta(days=1)

    if matches:
        return matches, None

    hint = (
        "在所选公历年内未找到与四柱完全一致的时刻。"
        "请核对四柱是否按「立春换年、节换月」排出；年初生人年柱可能属上一年，可勾选「同时搜索相邻公历年」重试。"
    )
    return [], hint
