"""打印小米云端最近对话记录的原始 JSON，用来排查 answer 字段。"""
import json
import os
import time
import urllib.parse
import urllib.request

tok = json.loads(open(os.path.expanduser("~/.mi.token"), encoding="utf-8").read())
cookie = (
    f"deviceId={CONFIG['device_id']}; "
    f"serviceToken={tok['micoapi'][1]}; userId={tok['userId']}"
)
q = urllib.parse.urlencode(
    {"source": "dialogu", "hardware": "L05C", "timestamp": str(int(time.time() * 1000)), "limit": "3"}
)
req = urllib.request.Request(
    "https://userprofile.mina.mi.com/device_profile/v2/conversation?" + q,
    headers={"Cookie": cookie, "User-Agent": "MiHome/6.0.103"},
)
d = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
print(d["data"][:2000])
