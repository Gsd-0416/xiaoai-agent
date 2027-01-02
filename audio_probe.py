"""录音探针：用本机麦克风录音，按时段打印音量（闭环调试用）。

用法：
  python audio_probe.py 5     # 录 5 秒，打印每 0.25 秒电平
"""
import sys
import time

import numpy as np
import sounddevice as sd

SR = 16000
WIN = 0.25


def record(seconds: float, samplerate: int = SR):
    data = sd.rec(int(seconds * samplerate), samplerate=samplerate, channels=1, dtype="float32")
    sd.wait()
    return data.flatten()


def levels(data, samplerate: int = SR, win: float = WIN):
    n = int(samplerate * win)
    out = []
    for i in range(0, len(data), n):
        seg = data[i:i + n]
        if len(seg) == 0:
            break
        out.append(float(np.sqrt((seg ** 2).mean())))
    return out


def show(data, t0=None, samplerate: int = SR, win: float = WIN):
    lv = levels(data, samplerate, win)
    t0 = time.time() - len(data) / samplerate if t0 is None else t0
    for i, v in enumerate(lv):
        t = t0 + i * win
        bar = "#" * int(min(40, v * 300))
        print(f"{t:7.2f}s {v:0.4f} {bar}")
    return lv


if __name__ == "__main__":
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 5
    t0 = time.time()
    data = record(secs)
    lv = show(data, t0)
    n_speech = sum(1 for v in lv if v > 0.01)
    print("speech windows: %d/%d" % (n_speech, len(lv)))

