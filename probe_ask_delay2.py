"""实测：5-4 指令 -> 云端对话记录可见，需要多久。"""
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
    await svc.miot_action(DID, (5, 4), ["现在几点", 0])
    print("sent", t0, flush=True)
    seen = False
    for i in range(90):
        await asyncio.sleep(1)
        try:
            recs = mi_records.fetch_records(3)
        except Exception:
            continue
        for r in recs:
            if r["query"] == "现在几点" and r["time"] >= t0 - 30:
                print("record visible after", round(time.time() - t0, 1), "s |", r["query"], "|", (r["answer"] or "")[:60], flush=True)
                seen = True
                break
        if seen:
            break
    if not seen:
        print("not seen in 90s", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
