"""测：发 5-4 指令后，MiNA 的 nlp_result_get 能不能马上拿到回答。"""
import asyncio
import os
import time

import mi_ua_patch  # noqa
from miservice import MiAccount, MiIOService, MiNAService

from agent_config import CONFIG
DID = CONFIG["speaker_did"]
from agent_config import CONFIG
DEVICE_ID = CONFIG["device_id"]


async def main() -> None:
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    mina = MiNAService(account)
    miio = MiIOService(account)
    await mina.device_list()
    await miio.miot_action(DID, (5, 4), ["现在播放的是什么歌", 0])
    t0 = time.time()
    for i in range(15):
        await asyncio.sleep(1)
        try:
            res = await mina.get_latest_ask(DEVICE_ID)
        except Exception as e:
            print(i, "err", e)
            continue
        print(round(time.time() - t0, 1), "->", str(res)[:400], flush=True)
        if res:
            break


if __name__ == "__main__":
    asyncio.run(main())
