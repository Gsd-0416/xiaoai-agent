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

# 加湿器 deerma.humidifier.jsqs（可选，config.json 里配了 humidifier_did 才启用）
HUMIDIFIER_DID = str(CONFIG.get("humidifier_did") or "")
HUMIDIFIER_POWER_PROP = (2, 1)      # Switch Status (bool)
HUMIDIFIER_FAN_PROP = (2, 5)        # Fan Level: 1-3 挡, 4=恒湿
HUMIDIFIER_TARGET_PROP = (2, 6)     # Target Humidity: 40-80
HUMIDIFIER_HUMIDITY_PROP = (3, 1)   # Relative Humidity
HUMIDIFIER_TEMP_PROP = (3, 7)       # Temperature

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
    republic.Tool(
        name="humidifier_power",
        description="开关加湿器。用户说打开/关闭加湿器、加湿器开一下时调用。",
        parameters={
            "type": "object",
            "properties": {
                "on": {"type": "boolean", "description": "true = 打开，false = 关闭"}
            },
            "required": ["on"],
        },
    ),
    republic.Tool(
        name="humidifier_status",
        description="查询加湿器状态：开关、当前湿度、室温、目标湿度、风速。",
        parameters={"type": "object", "properties": {}},
    ),
    republic.Tool(
        name="humidifier_set",
        description="设置加湿器的目标湿度（40-80）和/或风速（1-3 挡，4=恒湿模式）。",
        parameters={
            "type": "object",
            "properties": {
                "target_humidity": {"type": "integer", "description": "目标湿度 40-80"},
                "fan_level": {
                    "type": "integer",
                    "description": "风速挡位 1-3，或 4 表示恒湿模式",
                },
            },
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
    if call.name == "humidifier_power":
        return "正在打开加湿器。" if args.get("on") else "正在关闭加湿器。"
    if call.name == "humidifier_status":
        return "正在查看加湿器。"
    if call.name == "humidifier_set":
        return "正在设置加湿器。"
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

    if name == "humidifier_power":
        if not HUMIDIFIER_DID:
            return "未配置 humidifier_did（见 docs/knowledge-base.md）"
        on = bool(args.get("on"))
        code = await svc.miot_set_prop(HUMIDIFIER_DID, HUMIDIFIER_POWER_PROP, on)
        if code in (0, 1):
            return "已把加湿器" + ("打开" if on else "关闭")
        return f"操作失败（错误码 {code}）"

    if name == "humidifier_status":
        if not HUMIDIFIER_DID:
            return "未配置 humidifier_did（见 docs/knowledge-base.md）"
        try:
            power = await svc.miot_get_prop(HUMIDIFIER_DID, HUMIDIFIER_POWER_PROP)
            hum = await svc.miot_get_prop(HUMIDIFIER_DID, HUMIDIFIER_HUMIDITY_PROP)
            temp = await svc.miot_get_prop(HUMIDIFIER_DID, HUMIDIFIER_TEMP_PROP)
            target = await svc.miot_get_prop(HUMIDIFIER_DID, HUMIDIFIER_TARGET_PROP)
            fan = await svc.miot_get_prop(HUMIDIFIER_DID, HUMIDIFIER_FAN_PROP)
        except Exception as exc:  # noqa: BLE001
            return f"读取失败: {exc}"
        fan_names = {1: "1挡", 2: "2挡", 3: "3挡", 4: "恒湿模式"}
        return (
            f"加湿器{'开着' if power else '关着'}，当前湿度 {hum}%，室温 {temp} 度，"
            f"目标湿度 {target}%，风速 {fan_names.get(fan, fan)}"
        )

    if name == "humidifier_set":
        if not HUMIDIFIER_DID:
            return "未配置 humidifier_did（见 docs/knowledge-base.md）"
        msgs = []
        th = args.get("target_humidity")
        if th is not None:
            try:
                th = max(40, min(80, int(th)))
                code = await svc.miot_set_prop(HUMIDIFIER_DID, HUMIDIFIER_TARGET_PROP, th)
                msgs.append(
                    f"目标湿度设为 {th}%" if code in (0, 1) else f"设置目标湿度失败（{code}）"
                )
            except Exception as exc:  # noqa: BLE001
                msgs.append(f"设置目标湿度出错: {exc}")
        fl = args.get("fan_level")
        if fl is not None:
            try:
                fl = int(fl)
                if 1 <= fl <= 4:
                    code = await svc.miot_set_prop(HUMIDIFIER_DID, HUMIDIFIER_FAN_PROP, fl)
                    name_map = {1: "1挡", 2: "2挡", 3: "3挡", 4: "恒湿模式"}
                    msgs.append(
                        f"风速设为{name_map[fl]}"
                        if code in (0, 1)
                        else f"设置风速失败（{code}）"
                    )
                else:
                    msgs.append("风速只能是 1-4")
            except Exception as exc:  # noqa: BLE001
                msgs.append(f"设置风速出错: {exc}")
        return "；".join(msgs) if msgs else "没有可设置的参数"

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
