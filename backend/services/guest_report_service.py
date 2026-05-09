# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import logging
import secrets
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from backend.services.next_step_prompt_service import (
    create_next_step_prompt_result,
    request_deepseek_text_completion,
    run_deepseek_from_prompt,
)
from backend.services.report_service import generate_report
from backend.core.professional_analysis_prompt import build_professional_analysis_prompts
from backend.core.report import report_to_text
from backend.core.si_zhu_ten_gods import build_si_zhu_shi_shen_bundle
from backend.core.ziwei_prompt import format_ziwei_astrolabe_for_prompt

logger = logging.getLogger(__name__)

_kline_start_lock = threading.Lock()
_pro_analysis_start_lock = threading.Lock()

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
REPORTS_DIR = DATA / "reports"
GUESTS_DIR = DATA / "guests"


def _ensure_dirs() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    GUESTS_DIR.mkdir(parents=True, exist_ok=True)


def _sanitize_filename(component: str, max_len: int = 128) -> str:
    """只保留字母、数字、连字符、下划线，拒绝空结果与路径穿越字符。"""
    safe = "".join(c for c in component if c.isalnum() or c in "-_")[:max_len]
    if not safe:
        raise ValueError(f"经过安全过滤后文件名为空，拒绝操作: {component!r}")
    return safe


def _guest_file(guest_id: str) -> Path:
    safe = _sanitize_filename(guest_id)
    return GUESTS_DIR / f"{safe}.json"


def _report_file(report_id: str) -> Path:
    safe = _sanitize_filename(report_id)
    return REPORTS_DIR / f"{safe}.json"


def _atomic_write_json(path: Path, obj: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _persist_llm_progress(report_id: str, field: str, patch: Dict[str, Any]) -> None:
    """将大模型流式进度写入报告 JSON，供前端轮询展示。"""
    try:
        cur = load_report_by_id(report_id)
        cur[field] = {
            **patch,
            "updatedAt": datetime.now(timezone.utc).isoformat(),
        }
        _atomic_write_json(_report_file(report_id), cur)
    except Exception:
        pass


def build_completed_report_without_kline(
    guest_id: str,
    payload: Dict[str, Any],
    report_id: str,
    *,
    append_guest: bool = True,
) -> Dict[str, Any]:
    """本地完整报告（文本 + 大运逐年）；K 线在用户打开「人生K线」后由 DeepSeek 异步生成。"""
    _ensure_dirs()
    ziwei_raw = payload.get("ziwei")
    payload_for_bazi = {k: v for k, v in payload.items() if k != "ziwei"}
    report_data = generate_report(payload_for_bazi)
    ziwei_prompt_text = ""
    if isinstance(ziwei_raw, dict):
        ziwei_prompt_text = format_ziwei_astrolabe_for_prompt(ziwei_raw)
    report_text = report_to_text(report_data)
    luck_years = report_data.get("当前大运逐年分析") or []
    si_zhu_obj = report_data.get("四柱") or {}
    ri_zhu_str = str(report_data.get("日主") or "")
    core = {
        "四柱": si_zhu_obj,
        "四柱纳音": report_data.get("四柱纳音") or {},
        "格局": report_data.get("格局") or report_data.get("pattern") or "",
        "旺衰": report_data.get("strength") or "",
        "旺衰得分": report_data.get("旺衰得分"),
        "用神": report_data.get("用神") or report_data.get("usefulGod") or "",
        "八字刑冲合害": report_data.get("八字刑冲合害") or "",
        "地支刑冲合害破": report_data.get("地支刑冲合害破") or "",
        "日主": ri_zhu_str,
        "神煞": report_data.get("神煞") or {},
        "输入": report_data.get("输入") or {},
        "命宫": report_data.get("命宫") or "",
        "命宫简述": report_data.get("命宫简述") or "",
        "大运": report_data.get("大运") or [],
        "大运逐年分析": report_data.get("大运逐年分析") or {},
        "四柱十神": build_si_zhu_shi_shen_bundle(si_zhu_obj, ri_zhu_str),
    }

    path = _report_file(report_id)
    created_at = datetime.now(timezone.utc).isoformat()
    if path.is_file():
        try:
            old = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(old, dict) and old.get("createdAt"):
                created_at = str(old["createdAt"])
        except (json.JSONDecodeError, OSError):
            pass

    out: Dict[str, Any] = {
        "reportId": report_id,
        "guestId": guest_id,
        "createdAt": created_at,
        "status": "done",
        "error": None,
        "input": payload_for_bazi,
        "core": core,
        "ziwei": ziwei_raw if isinstance(ziwei_raw, dict) else None,
        "ziweiPromptText": ziwei_prompt_text,
        "reportText": report_text,
        "luckYears": luck_years,
        "chartPoints": [],
        "klineStatus": "idle",
        "klineError": None,
        "proAnalysisStatus": "idle",
        "proAnalysisText": "",
        "proAnalysisError": None,
        "proAnalysisProgress": None,
        "klineProgress": None,
    }
    _atomic_write_json(path, out)
    if append_guest:
        _append_guest_report(guest_id, report_id, created_at)
    return out


def _build_prompt_payload(
    report_data: Dict[str, Any],
    payload: Dict[str, Any],
    *,
    ziwei_prompt_text: str = "",
) -> Dict[str, Any]:
    si_zhu = report_data.get("四柱") or {}
    input_obj = report_data.get("输入") or {}
    solar_obj = input_obj.get("阳历出生") or {}
    da_yun = report_data.get("大运") or []
    first_da_yun = da_yun[0] if isinstance(da_yun, list) and da_yun else {}
    gender_cn = payload.get("gender", "男")
    return {
        "name": "",
        "gender": "Male" if gender_cn == "男" else "Female",
        "birthYear": int(solar_obj.get("年") or 1990),
        "yearPillar": str(si_zhu.get("年柱") or ""),
        "monthPillar": str(si_zhu.get("月柱") or ""),
        "dayPillar": str(si_zhu.get("日柱") or ""),
        "hourPillar": str(si_zhu.get("时柱") or ""),
        "startAge": int((first_da_yun or {}).get("起岁") or 1),
        "firstDaYun": str((first_da_yun or {}).get("干支") or report_data.get("当前大运") or ""),
        "ziWeiPromptText": ziwei_prompt_text,
    }


def _run_pro_analysis_background(report_id: str) -> None:
    try:
        data = load_report_by_id(report_id)
        payload = data.get("input")
        if not isinstance(payload, dict):
            raise ValueError("报告缺少 input")
        report_data = generate_report(payload)
        si_zhu_obj = report_data.get("四柱") or {}
        ri_zhu_str = str(report_data.get("日主") or "")
        si_zhu_shi_shen = build_si_zhu_shi_shen_bundle(si_zhu_obj, ri_zhu_str)
        excerpt = report_to_text(report_data)
        ziwei_prompt_text = str(data.get("ziweiPromptText") or "").strip()
        if not ziwei_prompt_text:
            zw = data.get("ziwei")
            if isinstance(zw, dict):
                ziwei_prompt_text = format_ziwei_astrolabe_for_prompt(zw).strip()
        system_p, user_p = build_professional_analysis_prompts(
            report_data,
            si_zhu_shi_shen,
            report_text_excerpt=excerpt,
            ziwei_prompt_text=ziwei_prompt_text,
        )
        text = request_deepseek_text_completion(
            system_p,
            user_p,
            timeout_sec=600,
            on_progress=lambda d: _persist_llm_progress(report_id, "proAnalysisProgress", d),
        )
        current = load_report_by_id(report_id)
        current["proAnalysisText"] = text
        current["proAnalysisStatus"] = "done"
        current["proAnalysisError"] = None
        current.pop("proAnalysisProgress", None)
        _atomic_write_json(_report_file(report_id), current)
    except Exception as e:
        logger.exception("命理师专业分析后台生成失败 report_id=%s", report_id)
        try:
            current = load_report_by_id(report_id)
            current["proAnalysisStatus"] = "error"
            current["proAnalysisError"] = str(e)
            current.pop("proAnalysisProgress", None)
            _atomic_write_json(_report_file(report_id), current)
        except Exception:
            pass


def _run_kline_background(report_id: str) -> None:
    try:
        data = load_report_by_id(report_id)
        payload = data.get("input")
        if not isinstance(payload, dict):
            raise ValueError("报告缺少 input")
        report_data = generate_report(payload)
        ziwei_prompt_text = str(data.get("ziweiPromptText") or "")
        prompt_res = create_next_step_prompt_result(
            _build_prompt_payload(report_data, payload, ziwei_prompt_text=ziwei_prompt_text)
        )
        user_prompt = str(prompt_res.get("userPrompt") or "")
        kline_res = run_deepseek_from_prompt(
            user_prompt,
            on_progress=lambda d: _persist_llm_progress(report_id, "klineProgress", d),
        )
        chart_points = kline_res.get("chartPoints") if isinstance(kline_res, dict) else []
        if not isinstance(chart_points, list):
            chart_points = []
        current = load_report_by_id(report_id)
        current["chartPoints"] = chart_points
        current["klineStatus"] = "done"
        current["klineError"] = None
        current.pop("klineProgress", None)
        _atomic_write_json(_report_file(report_id), current)
    except Exception as e:
        logger.exception("人生K线后台生成失败 report_id=%s", report_id)
        try:
            current = load_report_by_id(report_id)
            current["klineStatus"] = "error"
            current["klineError"] = str(e)
            current.pop("klineProgress", None)
            _atomic_write_json(_report_file(report_id), current)
        except Exception:
            pass


def create_report_and_start_full_generation(guest_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """同步生成完整报告并落盘；响应内 status=done，含四柱与全文。"""
    _ensure_dirs()
    report_id = secrets.token_hex(16)
    return build_completed_report_without_kline(
        guest_id, payload, report_id, append_guest=True
    )


def start_report_kline_generation(report_id: str) -> Dict[str, Any]:
    """打开「人生K线」时启动后台线程，调用 DeepSeek 生成 chartPoints；前端轮询 GET 同 ID。"""
    with _kline_start_lock:
        try:
            data = load_report_by_id(report_id)
        except KeyError:
            return {"status": "error", "detail": "报告不存在"}
        if data.get("status") != "done":
            return {"status": "error", "detail": "主报告尚未就绪"}
        pts = data.get("chartPoints")
        if isinstance(pts, list) and len(pts) > 0:
            return {"status": "already_done"}
        if data.get("klineStatus") == "pending":
            return {"status": "already_pending"}
        data["klineStatus"] = "pending"
        data["klineError"] = None
        data["klineProgress"] = {"phase": "queued", "chars": 0}
        _atomic_write_json(_report_file(report_id), data)
    th = threading.Thread(target=_run_kline_background, args=(report_id,), daemon=True)
    th.start()
    return {"status": "started"}


def start_report_pro_analysis(report_id: str) -> Dict[str, Any]:
    """打开「命理师专业分析」Tab 时启动后台线程；前端轮询 GET 同 ID。"""
    with _pro_analysis_start_lock:
        try:
            data = load_report_by_id(report_id)
        except KeyError:
            return {"status": "error", "detail": "报告不存在"}
        if data.get("status") != "done":
            return {"status": "error", "detail": "主报告尚未就绪"}
        txt = data.get("proAnalysisText")
        if isinstance(txt, str) and txt.strip():
            return {"status": "already_done"}
        if data.get("proAnalysisStatus") == "pending":
            return {"status": "already_pending"}
        data["proAnalysisStatus"] = "pending"
        data["proAnalysisError"] = None
        data["proAnalysisProgress"] = {"phase": "queued", "chars": 0}
        _atomic_write_json(_report_file(report_id), data)
    th = threading.Thread(target=_run_pro_analysis_background, args=(report_id,), daemon=True)
    th.start()
    return {"status": "started"}


def _append_guest_report(guest_id: str, report_id: str, created_at: str) -> None:
    path = _guest_file(guest_id)
    rec: Dict[str, Any] = {"guestId": guest_id, "reports": []}
    if path.is_file():
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(rec, dict):
                rec = {"guestId": guest_id, "reports": []}
        except (json.JSONDecodeError, OSError):
            rec = {"guestId": guest_id, "reports": []}
    reports = rec.get("reports")
    if not isinstance(reports, list):
        reports = []
    reports.insert(0, {"reportId": report_id, "createdAt": created_at})
    rec["guestId"] = guest_id
    rec["reports"] = reports[:200]
    _atomic_write_json(path, rec)


def load_report_by_id(report_id: str) -> Dict[str, Any]:
    path = _report_file(report_id)
    if not path.is_file():
        raise KeyError("报告不存在")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("报告数据损坏")
    return data


def list_guest_reports(guest_id: str) -> List[Dict[str, Any]]:
    path = _guest_file(guest_id)
    if not path.is_file():
        return []
    try:
        rec = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(rec, dict) and isinstance(rec.get("reports"), list):
            return [x for x in rec["reports"] if isinstance(x, dict)]
    except (json.JSONDecodeError, OSError):
        pass
    return []
