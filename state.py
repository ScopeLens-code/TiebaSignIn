"""签到状态记录（跨触发去重）

外部定时器（准点触发）和 GitHub 自带的 cron（兜底）会共用同一个 workflow。
这里用 state/last_run.json 记录"今天是否已经签到成功"，避免同一天重复签到、
重复推送企业微信消息。

状态文件随仓库提交，不需要额外的数据库、缓存或额外 secret。
"""

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

BJ_TZ = timezone(timedelta(hours=8))

# 状态文件位置：<仓库根目录>/state/last_run.json
STATE_PATH = Path(__file__).resolve().parent / "state" / "last_run.json"

# 同一天最多尝试次数：失败后允许补跑一次，避免推送刷屏
MAX_ATTEMPTS_PER_DAY = 2


def today_str() -> str:
    """当前北京时间的日期，如 2026-02-14。"""
    return datetime.now(BJ_TZ).strftime("%Y-%m-%d")


def load() -> dict:
    """读取状态文件；文件不存在或内容损坏时返回空 dict。"""
    try:
        text = STATE_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except OSError as e:
        logger.warning(f"状态文件读取失败，按空状态处理: {e}")
        return {}

    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        logger.warning(f"状态文件解析失败，按空状态处理: {e}")
        return {}

    return data if isinstance(data, dict) else {}


def should_skip(previous: dict) -> tuple[bool, str]:
    """判断今天是否应该跳过签到，返回 (是否跳过, 原因)。"""
    today = today_str()

    if previous.get("last_success_date") == today:
        return True, f"今天（{today}）已签到成功"

    if previous.get("attempt_date") == today:
        attempts = previous.get("attempts_today")
        if isinstance(attempts, int) and attempts >= MAX_ATTEMPTS_PER_DAY:
            return True, f"今天（{today}）已尝试 {attempts} 次仍未完全成功，不再重试"

    return False, ""


def build(
    previous: dict,
    *,
    status: str,
    total: int = 0,
    success: int = 0,
    error: int = 0,
    trigger: str = "",
) -> dict:
    """根据本次运行结果生成新的状态内容。

    Args:
        previous: 上一份状态（来自 load()）。
        status: ok / partial / error。
        total: 贴吧总数。
        success: 签到成功数。
        error: 签到失败数。
        trigger: 触发方式（schedule / workflow_dispatch / local）。
    """
    now = datetime.now(BJ_TZ)
    today = now.strftime("%Y-%m-%d")
    timestamp = now.isoformat(timespec="seconds")

    attempts = 1
    if previous.get("attempt_date") == today:
        prev_attempts = previous.get("attempts_today")
        if isinstance(prev_attempts, int):
            attempts = prev_attempts + 1

    new_state = dict(previous)
    new_state.update(
        {
            "schema": 1,
            "attempt_date": today,
            "attempts_today": attempts,
            "last_attempt_at": timestamp,
            "last_status": status,
            "last_total": total,
            "last_success": success,
            "last_error": error,
            "last_trigger": trigger,
        }
    )

    # 只有完全成功（没有失败贴吧）才记为"今天已签到"
    if status == "ok":
        new_state["last_success_date"] = today
        new_state["last_success_at"] = timestamp

    return new_state


def save(new_state: dict) -> None:
    """写入状态文件（自动创建 state 目录）。"""
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(
        json.dumps(new_state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
