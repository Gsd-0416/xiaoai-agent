"""测试 MIoT 3-1 (playing-state) 的读数，以及 3-4 (stop) 能否打断播报。"""
import asyncio
import os

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService, miio_command

from agent_config import CONFIG
DID = CONFIG["speaker_did"]


async def main() -> None:
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    svc = MiIOService(account)
    print("idle 3-1:", await svc.miot_get_prop(DID, (3, 1)), flush=True)
    await miio_command(svc, DID, "5-3 这是一段测试语音，用来检查播放状态属性，听到一半我会让它停下来。")
    for i in range(10):
        await asyncio.sleep(0.4)
        print(i, await svc.miot_get_prop(DID, (3, 1)), flush=True)
    print("stop ->", await miio_command(svc, DID, "3-4"), flush=True)
    await asyncio.sleep(1)
    print("after stop 3-1:", await svc.miot_get_prop(DID, (3, 1)), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
