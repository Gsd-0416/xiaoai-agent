"""闭环 2：A 不打断（看回答多长）/ B 中途 5-4 小爱同学 打断（看是否被切+在呢）。"""
import asyncio
import os
import threading
import time

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService

from audio_probe import record, show

DID = "931883567"
DUR = 24.0


async def main():
    a = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    s = MiIOService(a)
    t0 = time.time()
    holder = {}
    th = threading.Thread(target=lambda: holder.setdefault("d", record(DUR)))
    th.start()

    await asyncio.sleep(1.0)
    print("A t+1.0 trigger (no interrupt)", flush=True)
    await s.miot_action(DID, (5, 4), ["我们家有几只猫", 0])

    await asyncio.sleep(9.0)
    print("B t+10.0 trigger", flush=True)
    await s.miot_action(DID, (5, 4), ["我们家有几只猫", 0])
    await asyncio.sleep(1.2)
    print("B t+11.2 send 5-4 小爱同学", flush=True)
    await s.miot_action(DID, (5, 4), ["小爱同学", 0])

    th.join()
    print("levels:")
    show(holder["d"], t0)


if __name__ == "__main__":
    asyncio.run(main())

