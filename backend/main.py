# -*- coding: utf-8 -*-
from __future__ import annotations

import logging
import os
import time
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from backend.api.bazi_reverse import router as bazi_reverse_router
from backend.api.report import router as report_router
from backend.services.next_step_prompt_service import get_deepseek_api_key_state

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)

# ── Rate Limiter ──────────────────────────────────────────────────────
# 简易内存滑动窗口限流：每个 IP 在窗口期内最多允许 count 次请求
# 仅针对写入端点（POST/DELETE），读取端点不做限制


class _RateLimiter:
    """线程不安全的简易限流器（FastAPI 单进程同步路由够用）。"""

    def __init__(self, default_limit: int = 60, window_sec: float = 60.0) -> None:
        self._default_limit = default_limit
        self._window_sec = window_sec
        self._buckets: Dict[str, List[float]] = defaultdict(list)
        # 写入端点限流更严格
        self._write_limits: Dict[str, Tuple[int, float]] = {
            "/api/report/create": (10, 60.0),
            "/api/report/text": (20, 60.0),
        }

    def _is_write_path(self, path: str) -> bool:
        return (
            path.startswith("/api/report/create")
            or path.startswith("/api/report/by-id")
        )

    def check(self, request: Request) -> bool:
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window_sec = self._window_sec
        max_count = self._default_limit

        # 接入写路径专用的限流配置（更严格）
        for prefix, (limit, win) in self._write_limits.items():
            if request.url.path.startswith(prefix):
                max_count = limit
                window_sec = win
                break

        bucket = self._buckets[client_ip]
        # 清理过期记录
        cutoff = now - window_sec
        while bucket and bucket[0] < cutoff:
            bucket.pop(0)

        if len(bucket) >= max_count:
            return False

        bucket.append(now)
        return True


_rate_limiter = _RateLimiter()


async def _rate_limit_middleware(request: Request, call_next):
    # 仅限 API 路径
    path = request.url.path
    if path.startswith("/api/"):
        if not _rate_limiter.check(request):
            return JSONResponse(
                status_code=429,
                content={"detail": "请求过于频繁，请稍后再试。如需提高调用频率，请调整 _RateLimiter 配置。"},
            )
    response = await call_next(request)
    return response


# ── 安全响应头中间件 ──────────────────────────────────────────────────


class _SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """添加安全相关的 HTTP 响应头。"""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        if isinstance(response, Response):
            # 防止 MIME 类型嗅探
            response.headers.setdefault("X-Content-Type-Options", "nosniff")
            # 防止被嵌入 iframe（点击劫持）
            response.headers.setdefault("X-Frame-Options", "DENY")
            # 禁用浏览器自动检测已废弃特性
            response.headers.setdefault("X-XSS-Protection", "0")
            # 引用策略
            response.headers.setdefault("Referrer-Policy", "same-origin")
            # 基本 CSP —— 本地开发不做太严格限制，仅防基本 XSS
            response.headers.setdefault(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:;",
            )
        return response


# ── App 创建 ──────────────────────────────────────────────────────────

app = FastAPI(
    title="四柱预测 API",
    version="1.0.0",
    description="FastAPI backend for si-zhu-yu-ce-app",
)

# 限流中间件（最先执行）
app.middleware("http")(_rate_limit_middleware)

# 安全响应头（早于路由但晚于限流）
app.add_middleware(_SecurityHeadersMiddleware)

# CORS —— 仅允许已知的本地开发来源，明确列出允许的方法和请求头
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:18967",
        "http://127.0.0.1:18967",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=[
        "Accept",
        "Content-Type",
        "Authorization",
        "Origin",
        "X-Requested-With",
    ],
)

app.include_router(report_router)
app.include_router(bazi_reverse_router)

# 浏览器访问根路径：有构建产物则托管前端；否则返回 API 指引（避免裸 404）
_REPO_ROOT = Path(__file__).resolve().parent.parent
_FRONTEND_DIST = _REPO_ROOT / "frontend" / "dist"

if _FRONTEND_DIST.is_dir() and (_FRONTEND_DIST / "index.html").is_file():
    app.mount(
        "/",
        StaticFiles(directory=str(_FRONTEND_DIST), html=True),
        name="frontend",
    )
else:

    @app.get("/")
    def root() -> dict:
        return {
            "service": "四柱与紫微预测 API",
            "docs": "/docs",
            "health": "/api/health",
            "hint": "开发时请单独启动前端（例如 frontend 目录下 npm run dev）；生产可先 npm run build 再访问本页以加载打包资源。",
        }

# ── 启动时校验 DeepSeek API Key ────────────────────────────────────────
_api_key_state = get_deepseek_api_key_state()
if _api_key_state["configured"]:
    logger.info(
        "DeepSeek API Key 已就绪（来源: %s, 预览: %s）",
        _api_key_state["source"],
        _api_key_state["preview"],
    )
else:
    logger.warning(
        "DeepSeek API Key 未配置！"
        " 请在 ~/.zshrc 中设置 export DEEPSEEK_API_KEY='你的key' 后重启终端，"
        " 或通过环境变量传入。"
        " 人生K线与命理师专业分析（DeepSeek）将不可用；紫微斗数盘面仍可由前端 iztro 排盘并在报告中展示。"
    )

logger.info("FastAPI app initialized, LOG_LEVEL=%s", os.getenv("LOG_LEVEL", "INFO").upper())

