"""打印 L05C 各 ubus 接口的原始返回，排查为什么没有声音。"""
import asyncio
import json
import os
import sys

from miservice import MiAccount, MiNAService

from agent_config import CONFIG
DEVICE_ID = CONFIG["device_id"]


async def main() -> None:
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    s = MiNAService(account)
    await s.device_list()

    r = await s._ubus_request(DEVICE_ID, "player_get_play_status", "mediaplayer", {"media": "app_ios"})
    print("play_status:", json.dumps(r, ensure_ascii=False)[:600], flush=True)

    r = await s._ubus_request(DEVICE_ID, "text_to_speech", "mibrain", {"text": "测试"})
    print("tts:", json.dumps(r, ensure_ascii=False)[:600], flush=True)

    url = sys.argv[1] if len(sys.argv) > 1 else ""
    if url:
        r = await s._ubus_request(DEVICE_ID, "player_play_url", "mediaplayer",
                                  {"url": url, "type": 1, "media": "app_ios"})
        print("play_url:", json.dumps(r, ensure_ascii=False)[:600], flush=True)

    print("volume:", await s.player_set_volume(DEVICE_ID, 60))
    r = await s._ubus_request(DEVICE_ID, "player_get_play_status", "mediaplayer", {"media": "app_ios"})
    print("play_status2:", json.dumps(r, ensure_ascii=False)[:600], flush=True)


if __name__ == "__main__":
    asyncio.run(main())
