#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""根目录入口：转发到 scripts/start_prod.py（Windows / macOS / Linux 通用）。"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    script = Path(__file__).resolve().parent / "scripts" / "start_prod.py"
    raise SystemExit(subprocess.call([sys.executable, str(script), *sys.argv[1:]]))
