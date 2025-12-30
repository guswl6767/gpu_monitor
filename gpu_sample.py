#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import subprocess
import datetime
import os
from dotenv import load_dotenv

load_dotenv()

LOG_DIR = os.environ.get("GPU_LOG_DIR", "./gpu_logs")
KEEP_DAYS = int(os.environ.get("GPU_LOG_KEEP_DAYS", "30"))  # 기본 30일 보관


def get_log_path():
    today_str = datetime.date.today().strftime("%Y%m%d")
    os.makedirs(LOG_DIR, exist_ok=True)
    return os.path.join(LOG_DIR, f"gpu_log_{today_str}.csv")


def cleanup_old_logs():
    """KEEP_DAYS보다 오래된 gpu_log_YYYYMMDD.csv 삭제"""
    cutoff = datetime.date.today() - datetime.timedelta(days=KEEP_DAYS)
    if not os.path.exists(LOG_DIR):
        return

    for name in os.listdir(LOG_DIR):
        if not (name.startswith("gpu_log_") and name.endswith(".csv")):
            continue
        date_str = name[len("gpu_log_"):-4]  # 'gpu_log_' 이후 ~ '.csv' 이전
        try:
            d = datetime.datetime.strptime(date_str, "%Y%m%d").date()
        except ValueError:
            continue
        if d < cutoff:
            path = os.path.join(LOG_DIR, name)
            print(f"[CLEANUP] 오래된 로그 삭제: {path}")
            try:
                os.remove(path)
            except OSError as e:
                print(f"[WARN] 삭제 실패: {e}")


def get_gpu_stats():
    cmd = [
        "nvidia-smi",
        "--query-gpu=index,name,utilization.gpu,memory.used,memory.total",
        "--format=csv,noheader,nounits",
    ]
    out = subprocess.check_output(cmd, encoding="utf-8")
    lines = [l.strip() for l in out.splitlines() if l.strip()]
    stats = []
    for line in lines:
        idx, name, util, mem_used, mem_total = [x.strip() for x in line.split(",")]
        stats.append({
            "index": int(idx),
            "name": name,
            "util": float(util),
            "mem_used": float(mem_used),
            "mem_total": float(mem_total),
        })
    return stats


def append_log():
    log_path = get_log_path()
    ts = datetime.datetime.now().isoformat()
    stats = get_gpu_stats()
    # CSV: timestamp,gpu_index,util,memory_used,memory_total
    with open(log_path, "a", encoding="utf-8") as f:  # a = append
        for s in stats:
            f.write(f"{ts},{s['index']},{s['util']},{s['mem_used']},{s['mem_total']}\n")

    # 매번 실행할 때 오래된 로그 정리 (부하 거의 없음)
    cleanup_old_logs()


if __name__ == "__main__":
    append_log()
