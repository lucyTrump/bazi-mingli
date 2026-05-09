# -*- coding: utf-8 -*-
from __future__ import annotations

import re
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

# 白名单：只允许字母、数字、连字符、下划线（与 _sanitize_filename 一致）
_GUEST_ID_PATTERN = re.compile(r"^[a-zA-Z0-9\-_]+$")

InputMode = Literal["按阳历", "按阴历"]
Gender = Literal["男", "女"]
KlineStatus = Literal["idle", "pending", "done", "error"]


class SolarInput(BaseModel):
    year: int = Field(..., ge=1900, le=2100)
    month: int = Field(..., ge=1, le=12)
    day: int = Field(..., ge=1, le=31)
    hour: int = Field(..., ge=0, le=23)
    minute: int = Field(0, ge=0, le=59)


class LunarInput(BaseModel):
    year: int = Field(..., ge=1900, le=2100)
    month: int = Field(..., ge=1, le=12)
    day: int = Field(..., ge=1, le=30)
    leap_month: bool = False
    shi_chen_label: str = "巳(09:00-10:59)"


class GenerateReportRequest(BaseModel):
    input_mode: InputMode = "按阳历"
    solar: Optional[SolarInput] = None
    lunar: Optional[LunarInput] = None
    gender: Gender = "男"
    use_lunar: bool = True
    current_year: Optional[int] = None
    ziwei: Optional[Dict[str, Any]] = Field(
        default=None,
        description="前端 iztro 紫微本命盘 JSON；不入四柱计算，仅落盘与 LLM",
    )


class FullGenerateRequest(GenerateReportRequest):
    """创建完整报告（本地计算）；需携带游客 ID。"""

    guestId: str = Field(..., min_length=8, max_length=128)

    @field_validator("guestId", mode="before")
    @classmethod
    def _validate_guest_id(cls, v: object) -> str:
        s = str(v).strip() if v is not None else ""
        if not _GUEST_ID_PATTERN.match(s):
            raise ValueError(
                "guestId 只能包含字母、数字、连字符和下划线，"
                f"禁止路径穿越字符: {s!r}"
            )
        return s


class FullReportResponse(BaseModel):
    reportId: str
    guestId: str
    createdAt: str
    status: Literal["pending", "done", "error"] = "done"
    error: Optional[str] = None
    input: Dict[str, Any]
    core: Dict[str, Any]
    reportText: str = ""
    luckYears: List[Any] = Field(default_factory=list)
    chartPoints: List[Dict[str, Any]] = Field(default_factory=list)
    klineStatus: KlineStatus = Field(
        default="idle",
        description="人生K线：主报告就绪后为 idle；用户触发生成后为 pending/done/error",
    )
    klineError: Optional[str] = None
    proAnalysisStatus: KlineStatus = Field(
        default="idle",
        description="命理师专业分析（DeepSeek）：打开对应 Tab 后异步生成",
    )
    proAnalysisText: str = ""
    proAnalysisError: Optional[str] = None
    proAnalysisProgress: Optional[Dict[str, Any]] = Field(
        default=None,
        description="专业分析生成中的流式进度：phase、chars、updatedAt 等",
    )
    klineProgress: Optional[Dict[str, Any]] = Field(
        default=None,
        description="人生K线生成中的流式进度：phase、chars、round 等",
    )
    ziwei: Optional[Dict[str, Any]] = Field(default=None, description="iztro 紫微本命盘 JSON")
    ziweiPromptText: str = Field(default="", description="紫微十二宫文本，供 LLM 注入")


class ReportTextResponse(BaseModel):
    text: str


class ReverseFromPillarsRequest(BaseModel):
    """四柱 + 公历出生年反推可能的出生时刻（与排盘算法一致）。"""

    birth_year: int = Field(..., ge=1900, le=2100, description="公历出生年（检索范围为该年 1/1～12/31）")
    年柱: str = Field(..., min_length=2, max_length=8)
    月柱: str = Field(..., min_length=2, max_length=8)
    日柱: str = Field(..., min_length=2, max_length=8)
    时柱: str = Field(..., min_length=2, max_length=8)
    use_lunar: bool = Field(True, description="与首页「按节气排盘」一致：True 用 lunar_python 节气八字")
    expand_adjacent_years: bool = Field(
        False,
        description="当 birth_year 内无结果时，是否继续搜索 birth_year±1",
    )

    @field_validator("年柱", "月柱", "日柱", "时柱", mode="before")
    @classmethod
    def _strip_pillars(cls, v: object) -> str:
        return str(v).strip() if v is not None else ""


class ReverseFromPillarsResponse(BaseModel):
    matches: List[Dict[str, Any]]
    hint: Optional[str] = None
    yearsSearched: List[int] = Field(default_factory=list)

