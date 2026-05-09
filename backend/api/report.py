# -*- coding: utf-8 -*-
from __future__ import annotations

import logging
import re
from typing import Any, Dict

from fastapi import APIRouter, HTTPException

from backend.schemas import (
    FullGenerateRequest,
    FullReportResponse,
    GenerateReportRequest,
    ReportTextResponse,
)
from backend.services.guest_report_service import (
    create_report_and_start_full_generation,
    list_guest_reports,
    load_report_by_id,
    start_report_kline_generation,
    start_report_pro_analysis,
)
from backend.services.report_service import (
    generate_report_core,
    generate_report_text,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["report"])

# reportId 由 secrets.token_hex(16) 生成，只含小写十六进制字符
_REPORT_ID_PATTERN = re.compile(r"^[a-f0-9]{32}$")
_GUEST_ID_PATTERN = re.compile(r"^[a-zA-Z0-9\-_]+$")


def _validate_report_id(report_id: str) -> str:
    if not _REPORT_ID_PATTERN.match(report_id):
        raise HTTPException(status_code=400, detail=f"无效的 report_id 格式: {report_id!r}")
    return report_id


def _validate_guest_id(guest_id: str) -> str:
    if not _GUEST_ID_PATTERN.match(guest_id):
        raise HTTPException(status_code=400, detail="无效的 guest_id 格式")
    return guest_id


@router.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@router.post("/report/generate")
def api_generate_report(payload: GenerateReportRequest) -> Dict[str, Any]:
    try:
        return generate_report_core(payload.model_dump())
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"生成报告失败：{e}")


@router.post("/report/create", response_model=FullReportResponse)
def api_create_report(payload: FullGenerateRequest) -> FullReportResponse:
    """创建报告：同步生成完整本地报告（含四柱与文本），status 为 done。"""
    try:
        logger.info("api report/create: guest_id=%s", payload.guestId)
        data = payload.model_dump()
        guest_id = str(data.pop("guestId"))
        result = create_report_and_start_full_generation(guest_id, data)
        return FullReportResponse(**result)
    except Exception as e:
        logger.exception("api report/create failed: %s", str(e))
        raise HTTPException(status_code=400, detail=f"创建报告失败：{e}")


@router.post("/report/by-id/{report_id}/kline")
def api_start_report_kline(report_id: str) -> Dict[str, Any]:
    """启动人生 K 线生成（DeepSeek 异步）；前端轮询 GET /report/by-id/{id}。"""
    _validate_report_id(report_id)
    result = start_report_kline_generation(report_id)
    if result.get("status") == "error":
        raise HTTPException(status_code=400, detail=str(result.get("detail") or "无法启动 K 线生成"))
    return result


@router.post("/report/by-id/{report_id}/pro-analysis")
def api_start_report_pro_analysis(report_id: str) -> Dict[str, Any]:
    """启动命理师专业分析（DeepSeek 长文）；前端轮询 GET /report/by-id/{id}。"""
    _validate_report_id(report_id)
    result = start_report_pro_analysis(report_id)
    if result.get("status") == "error":
        raise HTTPException(
            status_code=400,
            detail=str(result.get("detail") or "无法启动专业分析生成"),
        )
    return result


@router.get("/report/by-id/{report_id}", response_model=FullReportResponse)
def api_get_report_by_id(report_id: str) -> FullReportResponse:
    _validate_report_id(report_id)
    try:
        data = load_report_by_id(report_id)
        return FullReportResponse(**data)
    except KeyError:
        raise HTTPException(status_code=404, detail="报告不存在")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"读取报告失败：{e}")


@router.get("/guest/{guest_id}/reports")
def api_list_guest_reports(guest_id: str) -> Dict[str, Any]:
    _validate_guest_id(guest_id)
    try:
        return {"guestId": guest_id, "reports": list_guest_reports(guest_id)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"读取游客记录失败：{e}")


@router.post("/report/text", response_model=ReportTextResponse)
def api_generate_report_text(payload: GenerateReportRequest) -> ReportTextResponse:
    try:
        return ReportTextResponse(text=generate_report_text(payload.model_dump()))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"生成文本失败：{e}")
