"""测试：换掉被小米云拉黑的 iOS UA 后，xiaomiio 的 device_list 是否恢复。"""
import asyncio
import os
import secrets
import string

import miservice.miaccount as miaccount
import miservice.miioservice as miioservice
from miservice import MiAccount, MiIOService

AGENT_ID = "".join(secrets.choice("0123456789ABCDEF") for _ in range(40))
CLIENT_ID = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(6))
ANDROID_UA = (
    f"Android-7.1.1-1.0.0-ONEPLUS A3010-136-{AGENT_ID} "
    "APP/xiaomi.smarthome APPV/62830"
)
miaccount.UA_MIIO = ANDROID_UA
miioservice.UA_MIIO = ANDROID_UA


async def main() -> None:
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    svc = MiIOService(account)
    devices = await svc.device_list()
    for d in devices:
        print(d.get("did"), "|", d.get("model"), "|", d.get("name"))


if __name__ == "__main__":
    asyncio.run(main())
