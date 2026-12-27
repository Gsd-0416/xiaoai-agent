"""对比 TTS 播报时 MiNA player_get_status 的读数，看能否当作 is_playing 的判断。"""
import asyncio
import os

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService, MiNAService, miio_command

from agent_config import CONFIG
DEVICE_ID = CONFIG["device_id"]
from agent_config import CONFIG
DID = CONFIG["speaker_did"]


async def main() -> None:
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    mina = MiNAService(account)
    miio = MiIOService(account)
    await mina.device_list()
    print("idle status:", await mina.player_get_status(DEVICE_ID), flush=True)
    await miio_command(miio, DID, "5-3 这是一段测试语音，用来检查播放状态下读取到什么数值，听到一半我会让它停下来。")
    for i in range(10):
        await asyncio.sleep(0.4)
        st = await mina.player_get_status(DEVICE_ID)
        print(i, st.get("status") if st else None, flush=True)
    print("pause ->", await mina.player_pause(DEVICE_ID), flush=True)
    await asyncio.sleep(1)
    st = await mina.player_get_status(DEVICE_ID)
    print("after pause:", st, flush=True)


if __name__ == "__main__":
    asyncio.run(main())
