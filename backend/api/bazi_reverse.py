# -*- coding: utf-8 -*-
from __future__ import annotations

import logging
from typing import List

from fastapi import APIRouter, HTTPException

from backend.schemas import ReverseFromPillarsRequest, ReverseFromPillarsResponse
from backend.core.reverse_time import reverse_si_zhu_in_solar_years

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/bazi", tags=["bazi"])


@router.post("/reverse-from-pillars", response_model=ReverseFromPillarsResponse)
def api_reverse_from_pillars(body: ReverseFromPillarsRequest) -> ReverseFromPillarsResponse:
    """根据四柱与公历出生年，枚举反推可能的阳历、阴历出生时刻。"""
    try:
        matches, hint = reverse_si_zhu_in_solar_years(
            [body.birth_year],
            body.年柱.strip(),
            body.月柱.strip(),
            body.日柱.strip(),
            body.时柱.strip(),
            use_lunar=body.use_lunar,
        )
    except ValueError as e:
        logger.info("reverse-from-pillars: %s", e)
        raise HTTPException(status_code=400, detail=str(e)) from e

    years_searched: List[int] = [body.birth_year]

    if matches:
        return ReverseFromPillarsResponse(matches=matches, hint=None, yearsSearched=years_searched)

    if body.expand_adjacent_years:
        extra = sorted({body.birth_year - 1, body.birth_year + 1})
        extra = [y for y in extra if 1900 <= y <= 2100]
        try:
            m2, h2 = reverse_si_zhu_in_solar_years(
                extra,
                body.年柱.strip(),
                body.月柱.strip(),
                body.日柱.strip(),
                body.时柱.strip(),
                use_lunar=body.use_lunar,
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e

        years_searched = extra
        if m2:
            return ReverseFromPillarsResponse(
                matches=m2,
                hint=(
                    f"在公历 {body.birth_year} 年内未找到匹配；"
                    f"已在相邻公历年 {extra[0]}、{extra[-1]} 检索到 {len(m2)} 个候选时刻"
                    "（立春前后年柱可能属上一年，属常见情况）。"
                ),
                yearsSearched=years_searched,
            )
        return ReverseFromPillarsResponse(
            matches=[],
            hint=h2
            or (
                f"在 {body.birth_year} 及相邻年 {extra} 内均未找到匹配；"
                "请核对四柱，或尝试关闭「按节气排盘」后重试。"
            ),
            yearsSearched=years_searched,
        )

    return ReverseFromPillarsResponse(
        matches=[],
        hint=hint,
        yearsSearched=years_searched,
    )
