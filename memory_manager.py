"""长期记忆：每日会话总结 + 实体关系 + 记忆索引。

目录（都在 data/memory/ 下，已被 .gitignore 排除）：
  daily/YYYY-MM-DD.md   每日总结
  entities.md           实体关系（家人、宠物、设备、偏好）
  index.md              记忆索引
  .state.json           上次总结的日期

手动用法：
  python memory_manager.py summarize [YYYY-MM-DD]
  python memory_manager.py entities
  python memory_manager.py index
  python memory_manager.py all

每天 00:00 之后由 xiaogpt 进程里的定时任务自动触发（见 llm_all_patch._daily_memory_loop）。
"""
import asyncio
import json
from datetime import date, datetime, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
MEM_DIR = DATA / "memory"
DAILY_DIR = MEM_DIR / "daily"
ENTITIES_PATH = MEM_DIR / "entities.md"
INDEX_PATH = MEM_DIR / "index.md"
STATE_PATH = MEM_DIR / ".state.json"
CHAT_LOG = DATA / "chat_log.jsonl"


def _load_cfg() -> dict:
    import yaml
    try:
        return yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


async def _llm(system_text: str, user_text: str) -> str:
    import republic
    cfg = _load_cfg()
    model = republic.get_model(
        cfg.get("model", "openai:gpt-4o-mini"),
        api_key=cfg.get("api_key") or None,
        api_base=cfg.get("api_base") or None,
        api_format=cfg.get("api_format") or None,
    )
    resp = await model.chat([republic.system(system_text), republic.user(user_text)])
    return (resp.text or "").strip()


def _day_of(ts: float) -> str:
    return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d")


def _collect_day(day: str) -> list[dict]:
    """某天的对话：chat_log（有 LLM 回答）+ 云端记录（补上 xiaogpt 没接住的）。"""
    items: list[dict] = []
    if CHAT_LOG.exists():
        for line in CHAT_LOG.read_text(encoding="utf-8", errors="ignore").splitlines():
            try:
                rec = json.loads(line)
            except Exception:
                continue
            try:
                if _day_of(rec.get("time", 0)) != day:
                    continue
            except Exception:
                continue
            q = (rec.get("query") or "").strip()
            if q:
                items.append({"query": q, "answer": (rec.get("answer") or "").strip()})
    try:
        import mi_records
        for r in mi_records.fetch_records(200):
            try:
                if _day_of(r.get("time", 0)) != day:
                    continue
            except Exception:
                continue
            q = (r.get("query") or "").strip()
            if not q:
                continue
            if any(q == it["query"] for it in items):
                continue
            items.append({"query": q, "answer": (r.get("answer") or "").strip()})
    except Exception:
        pass
    return items


async def daily_summary(day: str) -> str:
    recs = _collect_day(day)
    if not recs:
        return day + " 没有对话记录"
    lines = []
    for r in recs:
        lines.append("用户：" + r["query"])
        if r.get("answer"):
            lines.append("助手：" + r["answer"])
    text = "\n".join(lines)
    prompt = (
        "下面是 " + day + " 全天与小爱音箱（大模型）的对话记录。请写一份简洁的 Markdown 总结，"
        "包含：今天做过的事 / 用户告知的重要事实（人名、宠物、关系、偏好、设备）/ 未完成的约定。"
        "不要虚构，不要加无把握的推测。\n\n" + text[:20000]
    )
    summary = await _llm("你是记忆整理助手，负责把对话整理成长期记忆。", prompt)
    DAILY_DIR.mkdir(parents=True, exist_ok=True)
    f = DAILY_DIR / (day + ".md")
    f.write_text("# " + day + " 会话总结\n\n" + summary + "\n", encoding="utf-8")
    return "已写 " + str(f)


async def update_entities() -> str:
    parts = []
    if ENTITIES_PATH.exists():
        parts.append("## 现有实体记忆\n" + ENTITIES_PATH.read_text(encoding="utf-8")[:4000])
    daily_files = sorted(DAILY_DIR.glob("*.md"))[-14:]
    for f in daily_files:
        parts.append("## " + f.stem + "\n" + f.read_text(encoding="utf-8")[:2000])
    if not parts:
        return "没有可提炼的材料"
    prompt = (
        "根据下面的长期记忆材料，维护一份「实体关系」文档：\n"
        "- 家庭成员 / 宠物：名字、关系\n"
        "- 常用设备：名字、型号、控制方式\n"
        "- 偏好 / 习惯 / 约定\n"
        "要求：保留已有信息不丢，输出完整的最新文档（Markdown，用 ## 分节，可用列表）。\n\n"
        + "\n\n".join(parts)[:20000]
    )
    out = await _llm("你是知识整理助手。", prompt)
    MEM_DIR.mkdir(parents=True, exist_ok=True)
    ENTITIES_PATH.write_text(out + "\n", encoding="utf-8")
    return "已更新 " + str(ENTITIES_PATH)


def rebuild_index() -> str:
    MEM_DIR.mkdir(parents=True, exist_ok=True)
    lines = ["# 小爱同学 · 记忆索引", ""]
    lines.append("## 实体关系")
    lines.append("- [entities.md](entities.md) —— 家人 / 宠物 / 设备 / 偏好")
    lines.append("")
    lines.append("## 每日总结")
    for f in sorted(DAILY_DIR.glob("*.md"), reverse=True):
        first = ""
        for ln in f.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if ln and not ln.startswith("#"):
                first = ln[:80]
                break
        lines.append("- [" + f.stem + "](daily/" + f.name + ") —— " + first)
    INDEX_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return "已更新 " + str(INDEX_PATH)


def search(keyword: str, limit: int = 20) -> str:
    """在长期记忆 + 会话记忆里搜关键字。"""
    kw = (keyword or "").strip()
    if not kw:
        return "缺少 keyword"
    files = []
    if ENTITIES_PATH.exists():
        files.append(ENTITIES_PATH)
    if INDEX_PATH.exists():
        files.append(INDEX_PATH)
    files += sorted(DAILY_DIR.glob("*.md")) if DAILY_DIR.exists() else []
    am = DATA / "agent_memory.md"
    if am.exists():
        files.append(am)
    hits = []
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for ln in text.splitlines():
            if kw in ln:
                hits.append(f.name + ": " + ln.strip()[:200])
                if len(hits) >= limit:
                    return "\n".join(hits)
    return "\n".join(hits) if hits else "没有找到「" + kw + "」"


def _load_state() -> dict:
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_state(st: dict) -> None:
    MEM_DIR.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")


async def run_scheduled() -> str | None:
    """每天 00:00 之后调用：把「昨天」总结掉（只做一次）。"""
    yesterday = (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")
    st = _load_state()
    if st.get("last_day") == yesterday:
        return None
    if not _collect_day(yesterday):
        st["last_day"] = yesterday
        _save_state(st)
        return None
    await daily_summary(yesterday)
    await update_entities()
    rebuild_index()
    st["last_day"] = yesterday
    _save_state(st)
    return "已完成 " + yesterday + " 的每日总结"


def _main(argv) -> None:
    cmd = argv[1] if len(argv) > 1 else "all"
    if cmd == "summarize":
        day = argv[2] if len(argv) > 2 else (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")
        print(asyncio.run(daily_summary(day)))
        print(rebuild_index())
    elif cmd == "entities":
        print(asyncio.run(update_entities()))
        print(rebuild_index())
    elif cmd == "index":
        print(rebuild_index())
    elif cmd == "all":
        print(asyncio.run(run_scheduled()) or "nothing to do")
    elif cmd == "search":
        print(search(argv[2] if len(argv) > 2 else ""))
    else:
        print("用法: python memory_manager.py [summarize [YYYY-MM-DD] | entities | index | all | search KEYWORD]")


if __name__ == "__main__":
    import sys
    _main(sys.argv)

