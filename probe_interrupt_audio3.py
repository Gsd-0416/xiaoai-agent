"""闭环 3：录音 30 秒，三段实验，输出有声片段。

t+3   触发原生回答（不打断）
t+13  触发原生回答；t+13.8 发 5-4 小爱同学 1（静默）
t+21  触发原生回答；t+21.8 发 5-4 小爱同学 0（有声）
"""
import asyncio
import os
import threading
import time

import numpy as np

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService

from audio_probe import record

DID = "931883567"
DUR = 30.0
SR = 16000


def segments(data, t0, thresh=0.05, win=0.1, gap=0.5):
    n = int(SR * win)
    lv = []
    for i in range(0, len(data), n):
        seg = data[i:i + n]
        lv.append(float(np.sqrt((seg ** 2).mean())) if len(seg) else 0.0)
    segs = []
    cur = None
    for i, v in enumerate(lv):
        t = t0 + i * win
        if v > thresh:
            if cur is None:
                cur = [t, t]
            else:
                cur[1] = t
        else:
            if cur is not None and t - cur[1] > gap:
                segs.append(tuple(cur))
                cur = None
    if cur is not None:
        segs.append(tuple(cur))
    return [(round(a - t0, 1), round(b - t0, 1)) for a, b in segs]


async def main():
    a = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    s = MiIOService(a)
    t0 = time.time()
    holder = {}
    th = threading.Thread(target=lambda: holder.setdefault("d", record(DUR)))
    th.start()

    await asyncio.sleep(3.0)
    print("t+3 trigger (no interrupt)", flush=True)
    await s.miot_action(DID, (5, 4), ["我们家有几只猫", 0])

    await asyncio.sleep(10.0)
    print("t+13 trigger", flush=True)
    await s.miot_action(DID, (5, 4), ["我们家有几只猫", 0])
    await asyncio.sleep(0.8)
    print("t+13.8 send 5-4 小爱同学 1 (silent)", flush=True)
    await s.miot_action(DID, (5, 4), ["小爱同学", 1])

    await asyncio.sleep(7.2)
    print("t+21 trigger", flush=True)
    await s.miot_action(DID, (5, 4), ["我们家有几只猫", 0])
    await asyncio.sleep(0.8)
    print("t+21.8 send 5-4 小爱同学 0 (audible)", flush=True)
    await s.miot_action(DID, (5, 4), ["小爱同学", 0])

    th.join()
    print("speech segments (sec from t0):", segments(holder["d"], t0))


if __name__ == "__main__":
    asyncio.run(main())

