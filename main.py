#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
四柱预测程序 - 主入口
用法：
  python main.py
  python main.py --year 1990 --month 5 --day 15 --hour 10 --gender 女
  python main.py -y 2024 -m 4 -d 15 -H 14 -g 男 --json
"""

import argparse
import json

from backend.core.report import build_report, report_to_json, report_to_text


def parse_args():
    p = argparse.ArgumentParser(description="四柱预测（基于邵伟华《四柱预测学》）")
    p.add_argument("-y", "--year", type=int, default=1990, help="出生年（公历）")
    p.add_argument("-m", "--month", type=int, default=5, help="出生月")
    p.add_argument("-d", "--day", type=int, default=15, help="出生日")
    p.add_argument("-H", "--hour", type=int, default=10, help="出生时（0-23，将自动换算时辰）")
    p.add_argument("--minute", type=int, default=0, help="出生分")
    p.add_argument("-g", "--gender", choices=["男", "女"], default="男", help="性别")
    p.add_argument("--no-lunar", action="store_true", help="不使用 lunar 库，用公历近似排盘")
    p.add_argument("--json", action="store_true", help="输出完整 JSON")
    p.add_argument("--current-year", type=int, default=None, help="当前年份（默认今年）")
    return p.parse_args()


def main():
    args = parse_args()
    report = build_report(
        year=args.year,
        month=args.month,
        day=args.day,
        hour=args.hour,
        minute=args.minute,
        gender=args.gender,
        use_lunar=not args.no_lunar,
        current_year=args.current_year,
    )
    if args.json:
        print(report_to_json(report, ensure_ascii=False))
    else:
        print(report_to_text(report))


if __name__ == "__main__":
    main()
