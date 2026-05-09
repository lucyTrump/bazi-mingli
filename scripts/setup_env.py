# -*- coding: utf-8 -*-
"""
新机器一键：检测 Python / Node / npm，并安装后端 pip 依赖与前端 npm 依赖。
在 macOS、Windows、Linux 上均用「当前解释器」执行：python scripts/setup_env.py
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


MIN_PYTHON = (3, 9)


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def ok(msg: str) -> None:
    print(f"[ok] {msg}")


def warn(msg: str) -> None:
    print(f"[warn] {msg}")


def err(msg: str) -> None:
    print(f"[err] {msg}", file=sys.stderr)


def python_ok() -> bool:
    ver = sys.version_info[:2]
    if ver < MIN_PYTHON:
        err(f"需要 Python >= {MIN_PYTHON[0]}.{MIN_PYTHON[1]}，当前为 {ver[0]}.{ver[1]}")
        return False
    ok(f"Python {sys.version.split()[0]} ({sys.executable})")
    return True


def which_npm() -> str | None:
    return shutil.which("npm")


def which_node() -> str | None:
    return shutil.which("node")


def node_npm_ok() -> bool:
    node = which_node()
    npm = which_npm()
    if not node:
        err("未找到 node：请先安装 Node.js（https://nodejs.org/）")
        return False
    if not npm:
        err("未找到 npm：请检查 Node.js 安装是否完整")
        return False
    try:
        out = subprocess.run(
            [node, "-v"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        nv = (out.stdout or "").strip() or "?"
        ok(f"node {nv} ({node})")
    except OSError as e:
        warn(f"无法执行 node -v：{e}")
    try:
        out = subprocess.run(
            [npm, "-v"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        mv = (out.stdout or "").strip() or "?"
        ok(f"npm {mv} ({npm})")
    except OSError as e:
        warn(f"无法执行 npm -v：{e}")
    return True


def run_cmd(
    argv: list[str],
    *,
    cwd: Path,
    env: dict[str, str] | None = None,
) -> int:
    print(f"[run] {' '.join(argv)}  (cwd={cwd})")
    p = subprocess.run(argv, cwd=str(cwd), env=env)
    return int(p.returncode)


def ensure_env_files(root: Path, *, dry_run: bool) -> None:
    example = root / ".env.example"
    if not example.is_file():
        warn("未找到 .env.example，跳过环境文件初始化")
        return
    targets = [
        (root / ".env", "根目录 .env（后端 / dev.sh 等）"),
        (root / "frontend" / ".env", "frontend/.env（Vite 读取 VITE_*）"),
    ]
    for path, label in targets:
        if path.is_file():
            ok(f"已存在 {label}：{path.relative_to(root)}")
            continue
        if dry_run:
            print(f"[dry-run] 将创建 {label}：{path.relative_to(root)}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
        ok(f"已从 .env.example 创建 {label}：{path.relative_to(root)}")


def verify_imports(root: Path) -> bool:
    code = "import fastapi, uvicorn, openai"
    p = subprocess.run([sys.executable, "-c", code], cwd=str(root))
    if p.returncode != 0:
        err("导入 fastapi / uvicorn / openai 失败，请检查 pip 安装")
        return False
    ok("已可 import fastapi, uvicorn, openai")
    return True


def verify_frontend_deps(frontend: Path) -> bool:
    nm = frontend / "node_modules"
    if not nm.is_dir():
        err("frontend/node_modules 不存在，请先执行 npm install")
        return False
    ok("frontend/node_modules 已存在")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="环境监测与依赖安装（跨平台）")
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="只检测环境，不执行 pip / npm install",
    )
    parser.add_argument("--skip-pip", action="store_true", help="跳过 pip install")
    parser.add_argument("--skip-npm", action="store_true", help="跳过 npm install")
    parser.add_argument(
        "--init-env",
        action="store_true",
        help="若不存在则从 .env.example 创建根目录 .env 与 frontend/.env",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="与 --init-env 配合时只打印将创建的文件，不写入",
    )
    args = parser.parse_args()

    root = repo_root()
    req = root / "requirements.txt"
    frontend = root / "frontend"
    pkg = frontend / "package.json"

    print(f"项目根目录: {root}")
    if not req.is_file():
        err(f"未找到 {req}")
        return 1
    if not pkg.is_file():
        err(f"未找到 {pkg}")
        return 1

    if not python_ok():
        return 1
    if not node_npm_ok():
        return 1

    if args.init_env:
        ensure_env_files(root, dry_run=args.dry_run)

    if args.check_only:
        print("[check-only] 跳过安装步骤")
        pip_ok = verify_imports(root) if not args.skip_pip else True
        npm_ok = verify_frontend_deps(frontend) if not args.skip_npm else True
        return 0 if pip_ok and npm_ok else 1

    env = os.environ.copy()
    env.setdefault("PYTHONUTF8", "1")
    if sys.platform == "win32":
        env.setdefault("PYTHONIOENCODING", "utf-8")

    if not args.skip_pip:
        code = run_cmd(
            [sys.executable, "-m", "pip", "install", "-r", str(req)],
            cwd=root,
            env=env,
        )
        if code != 0:
            return code
        if not verify_imports(root):
            return 1

    if not args.skip_npm:
        code = run_cmd([which_npm() or "npm", "install"], cwd=frontend, env=env)
        if code != 0:
            return code
        if not verify_frontend_deps(frontend):
            return 1

    print("")
    ok("环境与依赖就绪")
    print("  开发：./dev.sh（macOS/Linux）或两个终端分别 uvicorn / npm run dev（见 README）")
    print("  生产式启动：python start_prod.py（或 python scripts/start_prod.py）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
