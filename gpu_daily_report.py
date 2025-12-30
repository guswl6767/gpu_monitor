#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import csv
import datetime
import statistics
import requests
from dotenv import load_dotenv

load_dotenv()

LOG_DIR = os.environ.get("GPU_LOG_DIR", "./gpu_logs")
WEBHOOK_URL = os.environ.get("SLACK_WEBHOOK_URL")


def get_today_log_path():
    today_str = datetime.date.today().strftime("%Y%m%d")
    return os.path.join(LOG_DIR, f"gpu_log_{today_str}.csv")


def load_today_rows():
    today = datetime.date.today()
    log_path = get_today_log_path()
    rows_by_gpu = {}

    if not os.path.exists(log_path):
        return rows_by_gpu

    with open(log_path, encoding="utf-8") as f:
        reader = csv.reader(f)
        for ts, idx, util, mem_used, mem_total in reader:
            dt = datetime.datetime.fromisoformat(ts)
            if dt.date() != today:
                continue
            idx = int(idx)
            util = float(util)
            mem_used = float(mem_used)
            mem_total = float(mem_total)
            rows_by_gpu.setdefault(idx, []).append((dt, util, mem_used, mem_total))
    return rows_by_gpu


def build_report():
    rows_by_gpu = load_today_rows()
    if not rows_by_gpu:
        return f"*T4 GPU Daily Report* ({datetime.date.today().isoformat()})\n오늘은 GPU 사용 로그가 없습니다. 🤔"

    lines = []
    lines.append(f"*T4 GPU Daily Report* ({datetime.date.today().isoformat()})")

    for idx, rows in sorted(rows_by_gpu.items()):
        utils = [r[1] for r in rows]
        mem_used = [r[2] for r in rows]
        mem_total = rows[0][3] if rows else 0.0

        avg_util = statistics.mean(utils)
        max_util = max(utils)
        avg_mem = statistics.mean(mem_used)
        max_mem = max(mem_used)

        high_util_count = sum(1 for u in utils if u >= 50)
        ratio_high = 100 * high_util_count / len(utils)

        lines.append(
            f"> *GPU {idx}*  \n"
            f"> • 평균 사용률: {avg_util:.1f}%  (최대 {max_util:.1f}%)  \n"
            f"> • 평균 메모리: {avg_mem:.0f}/{mem_total:.0f} MiB  (최대 {max_mem:.0f} MiB)  \n"
            f"> • 50% 이상 사용된 비율: {ratio_high:.1f}%"
        )

    return "\n".join(lines)


def send_to_slack(text: str):
    if not WEBHOOK_URL:
        raise RuntimeError("SLACK_WEBHOOK_URL 환경변수가 설정 안 되어 있음")
    resp = requests.post(WEBHOOK_URL, json={"text": text})
    resp.raise_for_status()


if __name__ == "__main__":
    report = build_report()
    send_to_slack(report)
