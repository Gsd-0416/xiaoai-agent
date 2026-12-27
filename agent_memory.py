"""长期对话记忆：Markdown 持久化（data/agent_memory.md）+ 上下文估算。

文件格式是一个可以直接看、直接改的 Markdown：

    # 小爱同学 · 长期记忆

    ## 摘要
    （较早对话压缩后的要点）

    ## 最近对话
    ### 用户
    …
    ### 助手
    …
"""
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MEM_PATH = BASE_DIR / "data" / "agent_memory.md"
LEGACY_JSON = BASE_DIR / "data" / "agent_memory.json"

MAX_CONTEXT_TOKENS = 1_000_000  # 上下文上限（百万级）
COMPRESS_AT = 0.5               # 用到 50% 上限时触发压缩
KEEP_RECENT = 20                # 压缩后保留的最近消息条数
MAX_MESSAGES = 200              # 条数兜底触发


def estimate_tokens(text: str) -> int:
    """粗略估算：CJK 字符按 1 token，其它字符按 4 字符 1 token。"""
    cjk = sum(1 for ch in text if ord(ch) > 0x2E7F)
    return cjk + (len(text) - cjk) // 4 + 1


def new_state() -> dict:
    return {"summary": "", "messages": []}


def _render(state: dict) -> str:
    parts = ["# 小爱同学 · 长期记忆", "", "## 摘要", ""]
    parts.append(state.get("summary", "").strip() or "（无）")
    parts += ["", "## 最近对话", ""]
    for m in state.get("messages", []):
        role = "用户" if m.get("role") == "user" else "助手"
        parts += [f"### {role}", "", (m.get("content") or "").strip(), ""]
    return "\n".join(parts).rstrip() + "\n"


def _parse(text: str) -> dict:
    state = new_state()
    m = re.search(r"## 摘要\s*\n(.*?)(?:\n## |\Z)", text, re.S)
    if m:
        summary = m.group(1).strip()
        state["summary"] = "" if summary in ("（无）", "") else summary
    if "## 最近对话" in text:
        body = text.split("## 最近对话", 1)[1]
        for block in re.split(r"(?m)^### ", body)[1:]:
            lines = block.splitlines()
            if not lines:
                continue
            head = lines[0].strip()
            content = "\n".join(lines[1:]).strip()
            if not content:
                continue
            role = "user" if "用户" in head else "assistant"
            state["messages"].append({"role": role, "content": content})
    return state


def save(state: dict) -> None:
    MEM_PATH.parent.mkdir(parents=True, exist_ok=True)
    MEM_PATH.write_text(_render(state), encoding="utf-8")


def load() -> dict:
    if MEM_PATH.exists():
        try:
            return _parse(MEM_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    if LEGACY_JSON.exists():  # 迁移旧的 json 记忆
        try:
            state = json.loads(LEGACY_JSON.read_text(encoding="utf-8"))
            state.setdefault("summary", "")
            state.setdefault("messages", [])
            save(state)
            LEGACY_JSON.unlink(missing_ok=True)
            return state
        except Exception:
            pass
    return new_state()


def total_tokens(state: dict) -> int:
    total = estimate_tokens(state.get("summary", ""))
    for m in state.get("messages", []):
        total += estimate_tokens(m.get("content", "")) + 4
    return total


def should_compress(state: dict) -> bool:
    return (
        total_tokens(state) >= MAX_CONTEXT_TOKENS * COMPRESS_AT
        or len(state.get("messages", [])) >= MAX_MESSAGES
    )
