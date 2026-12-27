"""让音箱直接播放一个公网音频 URL（通过 MiNA play_by_url）。"""
import asyncio
import os
import sys

from miservice import MiAccount, MiNAService

from agent_config import CONFIG
DEVICE_ID = CONFIG["device_id"]


async def main() -> None:
    url = sys.argv[1]
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    service = MiNAService(account)
    await service.device_list()
    print("play_by_url ->", await service.play_by_url(DEVICE_ID, url, _type=1), flush=True)
    await asyncio.sleep(14)


if __name__ == "__main__":
    asyncio.run(main())
