"""设置小爱音箱音量：python set_volume.py 10"""
import asyncio
import os
import sys

from miservice import MiAccount, MiNAService

from agent_config import CONFIG
DEVICE_ID = CONFIG["device_id"]


async def main() -> None:
    volume = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    service = MiNAService(account)
    await service.device_list()
    ok = await service.player_set_volume(DEVICE_ID, volume)
    print("set volume", volume, "->", ok)
    status = await service.player_get_status(DEVICE_ID)
    print("now:", status)


if __name__ == "__main__":
    asyncio.run(main())
