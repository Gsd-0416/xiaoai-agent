"""闭环 4：播 5-3 长 TTS，1.5s 后发 5-4 小爱同学 1（静默）——看能不能打断。"""
import asyncio
import os
import threading
import time

import numpy as np

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService

from audio_probe import record

DID = "931883567"
DUR = 20.0
SR = 16000

LONG_TEXT = (
    "这是一段比较长的测试语音，用来验证打断功能是否有效。如果这句话能被完整念完，"
    "说明打断没有起作用。请听到最后一句：全部播放结束。"
)


def segments(data, t0, thresh=0.05, win=0.1, gap=0.5):
    n = int(SR * win)
    lv = [float(np.sqrt((data[i:i + n] ** 2).mean())) for i in range(0, len(data), n)]
    segs, cur = [], None
    for i, v in enumerate(lv):
        t = t0 + i * win
        if v > thresh:
            if cur is None:
                cur = [t, t]
            else:
                cur[1] = t
        elif cur is not None and t - cur[1] > gap:
            segs.append(tuple(cur)); cur = None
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
    print("t+3 play 5-3 long text", flush=True)
    await s.miot_action(DID, (5, 3), [LONG_TEXT])
    await asyncio.sleep(1.5)
    print("t+4.5 send 5-4 小爱同学 1 (silent)", flush=True)
    await s.miot_action(DID, (5, 4), ["小爱同学", 1])

    th.join()
    print("speech segments:", segments(holder["d"], t0))


if __name__ == "__main__":
    asyncio.run(main())

