"""测试 MIoT 的 5-3（TTS）指令能否让 L05C 说话。"""
import asyncio
import os

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService, miio_command

from agent_config import CONFIG
DID = CONFIG["speaker_did"]


async def main() -> None:
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    svc = MiIOService(account)
    r = await miio_command(svc, DID, "5-3 暗号，这是通过接口直接播报的测试语音，口令是菠萝蜜。")
    print("miio_command ->", r, flush=True)


if __name__ == "__main__":
    asyncio.run(main())
