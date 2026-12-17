# -*- coding: utf-8 -*-
"""北京时间精准等待工具（GitHub Actions 定时任务专用）

GitHub 的 schedule 触发为尽力而为，高峰期排队可能延迟数分钟到二十分钟以上、整点最明显。
本脚本配合"cron 提前 20 分钟触发"使用：任务启动后先睡到目标北京时间，再放行后续步骤，
从而让任务的实际执行时刻精确落在配置的时间（默认北京时间 11:00:00）。

用法: TARGET_TIME=11:00 python wait_until.py
规则:
- 当前时间早于目标时刻: 精确等待至目标时刻;
- 目标时刻已过(触发被延误): 立即执行并在日志标注;
- TARGET_TIME 无效或缺省: 回退为默认 11:00。
"""
import os
import time
from datetime import datetime, timedelta, timezone

DEFAULT_TARGET_HHMM = (11, 0)  # 默认目标: 北京时间 11:00
CST = timezone(timedelta(hours=8))  # 中国不实行夏令时, 固定 UTC+8


def parse_target(raw):
    """解析 TARGET_TIME('HH:MM')，返回 (hh, mm)；无效则返回默认 11:00"""
    try:
        hh, mm = str(raw).strip().split(':')
        hh, mm = int(hh), int(mm)
        if 0 <= hh < 24 and 0 <= mm < 60:
            return hh, mm
    except Exception:
        pass
    return DEFAULT_TARGET_HHMM


def compute_wait_seconds(now, target_hhmm):
    """计算 now 到目标时刻的秒数；目标已过返回 0"""
    hh, mm = target_hhmm
    target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    remaining = (target - now).total_seconds()
    return max(0.0, remaining)


def main():
    hh, mm = parse_target(os.environ.get('TARGET_TIME', ''))
    target_label = f"{hh:02d}:{mm:02d}"
    now = datetime.now(CST)
    wait = compute_wait_seconds(now, (hh, mm))
    if wait <= 0:
        print(f"[wait] 当前北京时间 {now:%H:%M:%S}，目标时刻 {target_label} 已过，立即执行（本次触发被 GitHub 排队延误）")
        return
    print(f"[wait] 当前北京时间 {now:%H:%M:%S}，精确等待 {int(wait)} 秒，将于 {target_label}:00 准时执行")
    while True:
        remaining = compute_wait_seconds(datetime.now(CST), (hh, mm))
        if remaining <= 0:
            break
        # 每段最多睡 5 分钟，期间定期输出进度，避免 Actions 日志长时间无输出
        time.sleep(min(remaining, 300))
        remaining = compute_wait_seconds(datetime.now(CST), (hh, mm))
        if remaining > 0:
            print(f"[wait] 距目标时刻 {target_label} 还有 {int(remaining)} 秒（{datetime.now(CST):%Y-%m-%d %H:%M:%S}）")
    print(f"[wait] 已到北京时间 {datetime.now(CST):%Y-%m-%d %H:%M:%S}，开始执行任务")


if __name__ == '__main__':
    main()
