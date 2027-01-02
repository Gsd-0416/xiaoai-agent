"""闭环：录音 + 触发原生回答 + 打断（5-4 小爱同学）→ 看录音电平。"""
import asyncio
import os
import threading
import time

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService

from audio_probe import record, show

DID = "931883567"
DUR = 12.0


async def main():
    a = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    s = MiIOService(a)
    t0 = time.time()
    holder = {}
    th = threading.Thread(target=lambda: holder.setdefault("d", record(DUR)))
    th.start()
    await asyncio.sleep(1.0)
    print("t+1.0 trigger native answer", flush=True)
    await s.miot_action(DID, (5, 4), ["我们家有几只猫", 0])
    await asyncio.sleep(1.3)
    print("t+2.3 send 5-4 小爱同学", flush=True)
    await s.miot_action(DID, (5, 4), ["小爱同学", 0])
    th.join()
    print("levels:")
    show(holder["d"], t0)


if __name__ == "__main__":
    asyncio.run(main())

