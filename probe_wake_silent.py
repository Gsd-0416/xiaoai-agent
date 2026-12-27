"""连续发送 MIoT 5-1 (Wake Up)，测试能否静默打开音箱麦克风。"""
import asyncio
import os
import sys

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService, miio_command

from agent_config import CONFIG
DID = CONFIG["speaker_did"]


async def main() -> None:
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    svc = MiIOService(account)
    for i in range(rounds):
        r = await miio_command(svc, DID, "5-1")
        print(i, r, flush=True)
        await asyncio.sleep(3)


if __name__ == "__main__":
    asyncio.run(main())
