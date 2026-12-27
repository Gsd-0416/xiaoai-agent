"""量一下：发 5-4 指令后，云端记录要多久才出现（含回答）。"""
import asyncio
import os
import time

import mi_ua_patch  # noqa
from miservice import MiAccount, MiIOService
import mi_records

from agent_config import CONFIG
DID = CONFIG["speaker_did"]


async def main() -> None:
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    svc = MiIOService(account)
    t0 = time.time()
    await svc.miot_action(DID, (5, 4), ["现在播放的是什么歌", 0])
    print("sent at", t0)
    for i in range(25):
        await asyncio.sleep(1)
        try:
            recs = mi_records.fetch_records(2)
        except Exception as e:
            print(i, "err", e)
            continue
        latest = recs[0] if recs else None
        if latest and latest["time"] >= t0 - 1:
            print("found after", round(time.time() - t0, 1), "s:", latest["query"], "|", (latest["answer"] or "")[:40])
            if latest["answer"]:
                break
        else:
            print(i, "waiting, latest =", latest["query"] if latest else None)


if __name__ == "__main__":
    asyncio.run(main())
