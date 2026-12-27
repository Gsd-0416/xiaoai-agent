"""给大模型调用的工具：目前是卧室的灯（设备「卧室开关」xiaomi.switch.w1）。

所有操作都走 MIoT 接口（已由 mi_ua_patch 修好 UA）。
"""
import asyncio
import os
import time

import republic

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService

from agent_config import CONFIG

SWITCH_DID = str(CONFIG["switch_did"])
SWITCH_PROP = tuple(CONFIG["switch_prop"])  # 默认 (2, 1): Switch Status (bool)
SPEAKER_DID = str(CONFIG["speaker_did"])
XIAOAI_DIRECTIVE_ACTION = tuple(CONFIG["speaker_directive_action"])  # 执行文本指令

TOOLS = [
    republic.Tool(
        name="bedroom_light",
        description=(
            "开关卧室的灯（家里的「卧室开关」设备）。"
            "用户说开灯、关灯、把灯打开/关掉、开/关卧室灯时调用。"
        ),
        parameters={
            "type": "object",
            "properties": {
                "on": {
                    "type": "boolean",
                    "description": "true = 打开，false = 关闭",
                }
            },
            "required": ["on"],
        },
    ),
    republic.Tool(
        name="bedroom_light_state",
        description="查询卧室的灯现在是开着还是关着。",
        parameters={"type": "object", "properties": {}},
    ),
    republic.Tool(
        name="xiaoai_command",
        description=(
            "让小爱原生执行一条语音指令（相当于对音箱直接说这句话）。"
            "适用于小爱原生能做的事：打开QQ音乐、播放音乐、定闹钟、查天气等。"
        ),
        parameters={
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "要对小爱原生说的话，例如：打开QQ音乐",
                }
            },
            "required": ["text"],
        },
    ),
    republic.Tool(
        name="xiaoai_ask",
        description=(
            "向小爱原生提问并拿回它的回答（例如：现在播放的是什么歌、今天天气怎么样、明天几点日出）。"
        ),
        parameters={
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "要问小爱原生的问题"}
            },
            "required": ["text"],
        },
    ),
]

_service = None

# 我们自己发出去的指令会在云端生成对话记录，别让它再次触发大模型
_SUPPRESS: dict[str, float] = {}


def suppress_query(text: str, ttl: float = 60) -> None:
    _SUPPRESS[text.strip()] = time.time() + ttl


def is_suppressed(query: str) -> bool:
    now = time.time()
    for k in list(_SUPPRESS):
        if _SUPPRESS[k] < now:
            _SUPPRESS.pop(k, None)
    return query.strip() in _SUPPRESS


def _get_service() -> MiIOService:
    global _service
    if _service is None:
        account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
        _service = MiIOService(account)
    return _service


def describe_call(call) -> str:
    """给用户播报的工具动作描述。"""
    try:
        args = call.args or {}
    except Exception:
        args = {}
    if call.name == "bedroom_light":
        return "正在打开卧室的灯。" if args.get("on") else "正在关闭卧室的灯。"
    if call.name == "bedroom_light_state":
        return "正在查看卧室的灯。"
    if call.name == "xiaoai_command":
        text = str(args.get("text") or "").strip()
        return f"正在让小爱执行：{text}。" if text else "正在让小爱执行。"
    if call.name == "xiaoai_ask":
        text = str(args.get("text") or "").strip()
        return f"正在问小爱：{text}。" if text else "正在问小爱。"
    return "正在使用工具。"


async def execute_tool(call) -> str:
    """执行一个 ToolCall，返回给模型的文本结果。"""
    name = call.name
    try:
        args = call.args or {}
    except Exception:
        args = {}
    svc = _get_service()

    if name == "bedroom_light":
        on = bool(args.get("on"))
        code = await svc.miot_set_prop(SWITCH_DID, SWITCH_PROP, on)
        # 这台设备成功时返回的 code 是 1（不是 0）
        if code in (0, 1):
            return "已把卧室的灯" + ("打开" if on else "关闭")
        return f"操作失败（错误码 {code}）"

    if name == "bedroom_light_state":
        value = await svc.miot_get_prop(SWITCH_DID, SWITCH_PROP)
        return "卧室的灯现在是" + ("开着的" if value else "关着的")

    if name == "xiaoai_command":
        text = str(args.get("text") or "").strip()
        if not text:
            return "缺少 text 参数"
        suppress_query(text)
        code = await svc.miot_action(SPEAKER_DID, XIAOAI_DIRECTIVE_ACTION, [text, 0])
        return f"已让小爱执行：{text}（返回 {code}）"

    if name == "xiaoai_ask":
        text = str(args.get("text") or "").strip()
        if not text:
            return "缺少 text 参数"
        suppress_query(text)
        import mi_records

        baseline = 0.0
        try:
            before = await asyncio.to_thread(mi_records.fetch_records, 1)
            if before:
                baseline = before[0]["time"]
        except Exception:
            pass
        code = await svc.miot_action(SPEAKER_DID, XIAOAI_DIRECTIVE_ACTION, [text, 0])
        answer = await _wait_native_answer(text, baseline)
        if answer:
            return "小爱的回答：" + answer
        return f"小爱没有回答（指令返回 {code}）"

    return f"未知工具: {name}"


async def _wait_native_answer(text: str, baseline: float, timeout: float = 20.0) -> str:
    """轮询云端记录，等小爱原生的回答。

    注意：小米服务器的时间戳比本地慢 ~75 秒，所以不要拿 time.time() 当基准，
    而是用「发指令前的最新记录时间」当 baseline，找比它更新的记录。
    """
    import mi_records

    deadline = time.time() + timeout
    while time.time() < deadline:
        await asyncio.sleep(0.8)
        try:
            records = await asyncio.to_thread(mi_records.fetch_records, 5)
        except Exception:
            continue
        for r in records:
            if r["time"] > baseline and r["answer"]:
                q = (r.get("query") or "").strip()
                if text in q or q in text or not q:
                    return r["answer"]
    return ""
