"""测试用 MIoT 5-1 (Wake Up) 唤醒小爱音箱。"""
import asyncio
import os

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService, miio_command

from agent_config import CONFIG
DID = CONFIG["speaker_did"]


async def main() -> None:
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    svc = MiIOService(account)
    for cmd in ("5-1",):
        r = await miio_command(svc, DID, cmd)
        print(cmd, "->", r, flush=True)
        await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(main())
