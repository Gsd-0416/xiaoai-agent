"""读取小米云里的小爱对话记录，并合并本地大模型问答日志。"""
import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path

from agent_config import CONFIG

BASE_DIR = Path(__file__).resolve().parent
TOKEN_PATH = Path(os.path.expanduser("~/.mi.token"))
LLM_LOG = BASE_DIR / "data" / "chat_log.jsonl"

DEVICE_ID = CONFIG["device_id"]
HARDWARE = CONFIG["hardware"]
API = "https://userprofile.mina.mi.com/device_profile/v2/conversation"
UA = (
    "MiHome/6.0.103 (com.xiaomi.mihome; build:6.0.103.1; iOS 14.4.0) "
    "Alamofire/6.0.103 MICO/iOSApp/appStore/6.0.103"
)


def fetch_records(limit: int = 30) -> list[dict]:
    """拉取小米云端的最近对话记录（query + 小爱原生回答）。"""
    token = json.loads(TOKEN_PATH.read_text(encoding="utf-8"))
    cookie = (
        f"deviceId={DEVICE_ID}; "
        f"serviceToken={token['micoapi'][1]}; "
        f"userId={token['userId']}"
    )
    query = urllib.parse.urlencode(
        {
            "source": "dialogu",
            "hardware": HARDWARE,
            "timestamp": str(int(time.time() * 1000)),
            "limit": str(limit),
        }
    )
    req = urllib.request.Request(
        f"{API}?{query}",
        headers={"Cookie": cookie, "User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode())
    data = payload.get("data")
    records = json.loads(data).get("records", []) if isinstance(data, str) else []
    out = []
    for r in records:
        answers = r.get("answers") or []
        parts = []
        for a in answers:
            if not isinstance(a, dict):
                continue
            t = (a.get("tts") or {}).get("text") or ""
            if not t:
                t = (a.get("llm") or {}).get("text") or ""
            if t.strip():
                parts.append(t.strip())
        text = "; ".join(parts).strip()
        out.append(
            {
                "time": round(r.get("time", 0) / 1000, 3),
                "query": (r.get("query") or "").strip(),
                "answer": text,
            }
        )
    return out


def read_llm_log(limit: int = 100) -> list[dict]:
    """读取本地大模型问答日志。"""
    if not LLM_LOG.exists():
        return []
    lines = LLM_LOG.read_text(encoding="utf-8", errors="ignore").splitlines()[-limit:]
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except Exception:
            continue
    return out


def chat_items(limit: int = 30) -> list[dict]:
    """云端记录 + 本地大模型日志合并成一条时间线（新的在前）。"""
    records = fetch_records(limit)
    logs = read_llm_log(limit * 3)
    used = [False] * len(logs)
    items = []
    for r in records:
        q = r["query"]
        best, best_dt = None, None
        for i, lg in enumerate(logs):
            if used[i]:
                continue
            if (lg.get("query") or "").strip() != q:
                continue
            dt = abs(lg.get("time", 0) - r["time"])
            if dt > 180:
                continue
            if best_dt is None or dt < best_dt:
                best, best_dt = i, dt
        llm_answer = None
        if best is not None:
            used[best] = True
            llm_answer = logs[best].get("answer")
        items.append(
            {
                "time": r["time"],
                "query": q,
                # 已有大模型回答的，小爱原生的内容直接丢弃
                "xiaoai": None if llm_answer else (r["answer"] or None),
                "llm": llm_answer or None,
            }
        )
    for i, lg in enumerate(logs):
        if used[i]:
            continue
        items.append(
            {
                "time": lg.get("time", 0),
                "query": (lg.get("query") or "").strip(),
                "xiaoai": None,
                "llm": lg.get("answer"),
            }
        )
    items.sort(key=lambda x: x["time"], reverse=True)
    return items[:limit]
