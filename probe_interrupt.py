"""测试两种打断方式是否有效：
1) MiNA player_pause
2) MIoT 3-4 (stop)
"""
import asyncio
import os

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService, MiNAService, miio_command

from agent_config import CONFIG
DEVICE_ID = CONFIG["device_id"]
from agent_config import CONFIG
DID = CONFIG["speaker_did"]

TEXT_A = "第一段测试。这是一段很长的语音，如果可以听到最后一句，说明没有被打断。最后一句是苹果。"
TEXT_B = "第二段测试。这是一段很长的语音，如果可以听到最后一句，说明没有被打断。最后一句是香蕉。"


async def main() -> None:
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    mina = MiNAService(account)
    miio = MiIOService(account)
    await mina.device_list()

    await miio_command(miio, DID, "5-3 " + TEXT_A)
    await asyncio.sleep(1.5)
    print("mina pause ->", await mina.player_pause(DEVICE_ID), flush=True)
    await asyncio.sleep(3)

    await miio_command(miio, DID, "5-3 " + TEXT_B)
    await asyncio.sleep(1.5)
    print("miot 3-4 ->", await miio_command(miio, DID, "3-4"), flush=True)
    await asyncio.sleep(3)


if __name__ == "__main__":
    asyncio.run(main())
