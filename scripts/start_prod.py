# -*- coding: utf-8 -*-
"""
生产式启动：构建前端（可选跳过）、无 --reload 启动 uvicorn，由 FastAPI 托管 frontend/dist。
在 macOS、Windows、Linux：python scripts/start_prod.py
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def load_root_dotenv(root: Path) -> None:
    """将根目录 .env 中键值合并进当前进程环境（不覆盖已有环境变量）。"""
    path = root / ".env"
    if not path.is_file():
        return
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        if not key:
            continue
        val = val.strip()
        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
            val = val[1:-1]
        if key not in os.environ:
            os.environ[key] = val


def which_npm() -> str | None:
    return shutil.which("npm")


def run_cmd(argv: list[str], *, cwd: Path) -> int:
    print(f"[run] {' '.join(argv)}  (cwd={cwd})")
    return int(subprocess.run(argv, cwd=str(cwd)).returncode)


def main() -> int:
    parser = argparse.ArgumentParser(description="生产式启动（无热重载，托管已构建前端）")
    parser.add_argument("--host", default=os.environ.get("HOST", "0.0.0.0"), help="绑定地址")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "8000")),
        help="监听端口",
    )
    parser.add_argument(
        "--skip-build",
        action="store_true",
        help="跳过 npm run build（要求 frontend/dist 已存在且有效）",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="uvicorn worker 数量（>1 时内存限流等为进程内独立；默认 1）",
    )
    args = parser.parse_args()

    root = repo_root()
    frontend = root / "frontend"
    dist = frontend / "dist"
    index = dist / "index.html"

    load_root_dotenv(root)

    if not args.skip_build:
        npm = which_npm()
        if not npm:
            print("[err] 未找到 npm，无法构建前端", file=sys.stderr)
            return 1
        code = run_cmd([npm, "run", "build"], cwd=frontend)
        if code != 0:
            return code
    else:
        print("[skip-build] 假定前端已构建")

    if not index.is_file():
        print(f"[err] 未找到 {index}，请先构建前端或去掉 --skip-build", file=sys.stderr)
        return 1

    argv = [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.main:app",
        "--host",
        args.host,
        "--port",
        str(args.port),
    ]
    if args.workers > 1:
        argv.extend(["--workers", str(args.workers)])

    print(f"[info] 访问 http://{args.host}:{args.port}/ （0.0.0.0 时请本机用 localhost）")
    return run_cmd(argv, cwd=root)


if __name__ == "__main__":
    raise SystemExit(main())
