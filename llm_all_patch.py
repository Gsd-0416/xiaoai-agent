"""小爱音箱 xiaogpt 的本地补丁：

1. 所有提问都交给大模型（不再要求「请 / 帮我」开头），纯唤醒词「小爱同学」除外。
2. 手搓 agent loop：tool calling（agent_tools.py）+ 长期记忆（agent_memory.py，
   百万级上下文 + 自动压缩）+ 思考/工具状态播报（MIoT 5-3）。
3. 「持续对话」期间自动补唤醒（每 KEEP_AWAKE_INTERVAL 秒）。
4. 打断小爱原生回答：实测 L05C 上 MiNA player_pause 无效、MIoT 3-4 (stop) 有效。
5. 每轮大模型问答写进 data/chat_log.jsonl，供 webui.py 显示。
"""
import asyncio
import json
import time
from pathlib import Path

import republic
from miservice import miio_command
from xiaogpt.bot import Chatbot
from xiaogpt.xiaogpt import MiGPT, WAKEUP_KEYWORD

import agent_memory
from agent_tools import TOOLS, describe_call, execute_tool, is_suppressed

# 仍走小爱原生、不送给大模型的指令（可按需增减）
SKIP_PREFIXES: tuple[str, ...] = ()
# 持续对话时多久补一次唤醒（秒）
KEEP_AWAKE_INTERVAL = 8

LLM_LOG = Path(__file__).resolve().parent / "data" / "chat_log.jsonl"

CAPABILITY_HINT = (
    "你有 miot_devices 可以查看家里有哪些设备，miot_spec 可以查某个设备型号的 MIoT 规格"
    "（siid/piid）。如果现有工具做不到、但能用 MIoT 属性/动作实现，就用 create_tool "
    "给自己写一个新工具（Python 代码，async def run(args) -> str；可用 "
    "from agent_tools import _get_service 拿到 MiIOService）。"
    "写完后立即可调用；写错了可以再 create_tool 覆盖修改。"
    "MiIOService 常用 API：await svc.miot_get_prop(did, (siid, piid)) 读属性；"
    "await svc.miot_set_prop(did, (siid, piid), value) 写属性；"
    "await svc.miot_action(did, (siid, aiid), [参数]) 调动作；"
    "await svc.device_list() 设备列表。"
)


def _need_ask_gpt(self, record) -> bool:
    if not record:
        return False
    query = (record.get("query") or "").strip()
    if not query:
        return False
    # 纯唤醒词（"小爱同学" / "小爱同学？"）不送大模型，交给音箱自己处理
    bare = query.strip(" ？?！!。.,，~～")
    if bare == WAKEUP_KEYWORD:
        return False
    if is_suppressed(query):
        return False
    if any(query.startswith(p) for p in SKIP_PREFIXES):
        return False
    return True


MiGPT.need_ask_gpt = _need_ask_gpt


MUTE_VOLUME = 5    # 最低音量（L05C 下限就是 5，实测 5 已经听不见）
SPEAK_VOLUME = 10  # 播报大模型回答时的音量


async def _set_volume(self, volume: int) -> None:
    try:
        await self.miio_service.miot_set_prop(self.config.mi_did, (2, 1), int(volume))
    except Exception:
        pass


async def _announce(self, text: str) -> None:
    """MIoT 5-3 播报一句状态提示（临时升到 SPEAK_VOLUME，播完降回 MUTE_VOLUME）。"""
    await _set_volume(self, SPEAK_VOLUME)
    try:
        await miio_command(self.miio_service, self.config.mi_did, f"5-3 {text}")
        await asyncio.sleep(min(6.0, len(text) / 4.5 + 0.4))
    except Exception:
        pass
    finally:
        await _set_volume(self, MUTE_VOLUME)


def _memory_context() -> str:
    """长期记忆注入 system prompt：实体关系 + 记忆索引。"""
    parts = []
    try:
        import memory_manager as mm
        if mm.ENTITIES_PATH.exists():
            parts.append("【长期记忆 · 实体关系】\n" + mm.ENTITIES_PATH.read_text(encoding="utf-8").strip()[:4000])
        if mm.INDEX_PATH.exists():
            parts.append("【长期记忆 · 索引】\n" + mm.INDEX_PATH.read_text(encoding="utf-8").strip()[:2000])
    except Exception:
        pass
    return "\n\n".join(parts)


def _build_messages(self, state: dict, query: str):
    parts = [self.config.prompt or ""]
    if state.get("summary"):
        parts.append("以下是更早对话的要点摘要：\n" + state["summary"])
    mem = _memory_context()
    if mem:
        parts.append(mem)
    parts.append(CAPABILITY_HINT)
    sys_text = "\n\n".join(p for p in parts if p)
    messages = [republic.system(sys_text)] if sys_text else []
    for m in state.get("messages", []):
        if m.get("role") == "user":
            messages.append(republic.user(m.get("content", "")))
        else:
            messages.append(republic.assistant(m.get("content", "")))
    messages.append(republic.user(query))
    return messages


async def _compress_if_needed(self, state: dict, **options) -> None:
    """上下文快满时，把较早的对话压缩成摘要。"""
    if not agent_memory.should_compress(state):
        return
    old = state["messages"][:-agent_memory.KEEP_RECENT]
    if not old:
        return
    lines = []
    for m in old:
        who = "用户" if m.get("role") == "user" else "助手"
        lines.append(f"{who}: {m.get('content', '')}")
    prompt = (
        "请把下面这些较早的对话压缩成简洁的要点摘要（保留事实、偏好、未完成事项）：\n\n"
        + "\n".join(lines)
    )
    try:
        resp = await self.model.chat(
            [republic.system("你是对话摘要助手。"), republic.user(prompt)]
        )
        summary = (resp.text or "").strip()
        state["summary"] = (state.get("summary", "") + "\n" + summary).strip()
        state["messages"] = state["messages"][-agent_memory.KEEP_RECENT:]
        agent_memory.save(state)
        print("[memory] 已压缩较早对话为摘要")
    except Exception:
        pass


async def _agent_ask(self, query, **options):
    """手搓 agent loop：思考播报 → 调模型 → 工具播报/执行 → 最终回答，并持久化记忆。"""
    state = agent_memory.load()
    await _announce(self, "让我想想。")
    messages = _build_messages(self, state, query)
    response = await self.model.chat(messages, tools=TOOLS, **options)
    for _ in range(10):
        calls = response.message.tool_calls
        if not calls:
            break
        messages.append(response.message)
        for call in calls:
            await _announce(self, describe_call(call))
            loud = call.name in ("xiaoai_command", "xiaoai_ask")
            if loud:
                await _set_volume(self, SPEAK_VOLUME)
            try:
                result = await execute_tool(call)
            except Exception as exc:  # noqa: BLE001
                result = f"工具执行出错: {exc}"
            finally:
                if loud:
                    await _set_volume(self, MUTE_VOLUME)
            messages.append(republic.tool(call, result))
        response = await self.model.chat(messages, tools=TOOLS, **options)
    text = (response.text or "").strip()
    if not text:
        text = "这个操作我暂时没搞定：工具调用出了点问题，可以再试一次或换个说法。"
    state["messages"].append({"role": "user", "content": query})
    state["messages"].append({"role": "assistant", "content": text})
    agent_memory.save(state)
    await _compress_if_needed(self, state)
    print(text)
    return text


async def _logged_ask(self, query, **options):
    answer = await _agent_ask(self, query, **options)
    try:
        LLM_LOG.parent.mkdir(parents=True, exist_ok=True)
        with LLM_LOG.open("a", encoding="utf-8") as f:
            f.write(
                json.dumps(
                    {"time": time.time(), "query": query, "answer": answer},
                    ensure_ascii=False,
                )
                + "\n"
            )
    except Exception:
        pass
    return answer


Chatbot.ask = _logged_ask

_orig_speak = MiGPT.speak


async def _speak(self, text_stream):
    """播报大模型回答前后切换音量（静音原生 ↔ 能听见）。"""
    await _set_volume(self, SPEAK_VOLUME)
    try:
        await _orig_speak(self, text_stream)
    finally:
        await _set_volume(self, MUTE_VOLUME)


MiGPT.speak = _speak


_orig_init_all_data = MiGPT.init_all_data


async def _init_all_data(self, *args, **kwargs):
    # 登录、初始化完成后，先把音量降到最低（静音原生）
    result = await _orig_init_all_data(self, *args, **kwargs)
    await _set_volume(self, MUTE_VOLUME)
    return result


MiGPT.init_all_data = _init_all_data


async def _stop_if_xiaoai_is_playing(self):
    """让小爱原生回答「听不见」：把音量降到最低（5）。大模型播报前会临时升回去。"""
    await _set_volume(self, MUTE_VOLUME)


MiGPT.stop_if_xiaoai_is_playing = _stop_if_xiaoai_is_playing
_LAST_STOP_TS = 0.0


async def _silent_do_tts(self, value):
    """do_tts 只用来念「正在问 xxx 请耐心等待」这句，改成不念（少一次播报）。"""
    return None


MiGPT.do_tts = _silent_do_tts

_orig_run_forever = MiGPT.run_forever


async def _keep_awake(self) -> None:
    while True:
        await asyncio.sleep(KEEP_AWAKE_INTERVAL)
        if not getattr(self, "in_conversation", False):
            continue
        # 只在「空闲等下一句」时补唤醒；正在处理问题时不打扰
        if not self.polling_event.is_set() or not self.last_record.empty():
            continue
        try:
            await self.wakeup_xiaoai()
        except Exception:
            pass


async def _daily_memory_loop(self) -> None:
    """每天 00:00 之后把「昨天」的会话总结成记忆（一天只做一次）。"""
    while True:
        try:
            import memory_manager
            msg = await memory_manager.run_scheduled()
            if msg:
                print("[memory] " + msg)
        except Exception:
            pass
        await asyncio.sleep(600)


async def _run_forever(self) -> None:
    # 修正 last_timestamp：云端记录的 time 用的是音箱时钟（比本机慢十几分钟），
    # 而 xiaogpt 默认用本机时间当起点，重启后这段时间的提问会被当成旧记录跳过。
    try:
        import mi_records

        recs = await asyncio.to_thread(mi_records.fetch_records, 1)
        if recs:
            self.last_timestamp = int(float(recs[0]["time"]) * 1000)
    except Exception:
        pass
    await _set_volume(self, MUTE_VOLUME)
    task = asyncio.create_task(_keep_awake(self))
    mem_task = asyncio.create_task(_daily_memory_loop(self))
    try:
        await _orig_run_forever(self)
    finally:
        task.cancel()
        mem_task.cancel()


MiGPT.run_forever = _run_forever
