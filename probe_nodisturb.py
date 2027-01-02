"""测「勿扰模式」(7-1) 能否让原生回答闭嘴：开/关各触发一次 5-4 指令，用录音对比。"""
import asyncio
import os
import threading
import time

import numpy as np
import sounddevice as sd

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService

DID = "931883567"
SR = 16000


def record(seconds):
    data = sd.rec(int(seconds * SR), samplerate=SR, channels=1, dtype="float32")
    sd.wait()
    return data.flatten()


def segments(data, t0, thresh=0.05, win=0.1, gap=0.5):
    n = int(SR * win)
    lv = [float(np.sqrt((data[i:i + n] ** 2).mean())) for i in range(0, len(data), n)]
    segs, cur = [], None
    for i, v in enumerate(lv):
        t = t0 + i * win
        if v > thresh:
            cur = [t, t] if cur is None else [cur[0], t]
        elif cur is not None and t - cur[1] > gap:
            segs.append(tuple(cur)); cur = None
    if cur is not None:
        segs.append(tuple(cur))
    return [(round(a - t0, 1), round(b - t0, 1)) for a, b in segs]


async def main():
    a = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    s = MiIOService(a)
    # 预热声卡，避免首次 sd.rec 的启动延迟
    sd.rec(int(0.2 * SR), samplerate=SR, channels=1, dtype="float32"); sd.wait()

    await s.miot_set_prop(DID, (2, 1), 10)          # 音量先恢复到 10
    print("no-disturb before:", await s.miot_get_prop(DID, (7, 1)))

    t0 = time.time()
    holder = {}
    th = threading.Thread(target=lambda: holder.setdefault("d", record(20.0)))
    th.start()

    await asyncio.sleep(2.0)
    print("A: no-disturb ON, trigger", flush=True)
    await s.miot_set_prop(DID, (7, 1), True)
    await s.miot_action(DID, (5, 4), ["我们家有几只猫", 0])

    await asyncio.sleep(8.0)
    print("B: no-disturb OFF, trigger", flush=True)
    await s.miot_set_prop(DID, (7, 1), False)
    await s.miot_action(DID, (5, 4), ["我们家有几只猫", 0])

    th.join()
    print("segments:", segments(holder["d"], t0))


if __name__ == "__main__":
    asyncio.run(main())

