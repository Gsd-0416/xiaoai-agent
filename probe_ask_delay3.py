"""再测一次：unique 文本 -> 云端记录；打印记录时间与本地时间对比。"""
import asyncio
import datetime
import os
import time

import mi_ua_patch  # noqa
from miservice import MiAccount, MiIOService
import mi_records

from agent_config import CONFIG
DID = CONFIG["speaker_did"]
TEXT = "这是哪首歌"


async def main() -> None:
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    svc = MiIOService(account)
    t0 = time.time()
    code = await svc.miot_action(DID, (5, 4), [TEXT, 0])
    print("sent", datetime.datetime.fromtimestamp(t0).strftime("%H:%M:%S"), "code", code, flush=True)
    for i in range(45):
        await asyncio.sleep(1)
        try:
            recs = mi_records.fetch_records(3)
        except Exception:
            continue
        for r in recs:
            if r["query"] == TEXT:
                rt = datetime.datetime.fromtimestamp(r["time"]).strftime("%H:%M:%S")
                print("found after", round(time.time() - t0, 1), "s; record time", rt, "|", (r["answer"] or "")[:50], flush=True)
                return
    print("not found in 45s", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
