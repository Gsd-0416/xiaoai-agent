"""查看家里开关（xiaomi.switch.w1）的各路开关状态。"""
import asyncio
import os

import mi_ua_patch  # noqa: F401
from miservice import MiAccount, MiIOService

from agent_config import CONFIG
DID = CONFIG["switch_did"]


async def main() -> None:
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    svc = MiIOService(account)
    for iid in ((2, 1), (5, 1), (7, 1)):
        try:
            value = await svc.miot_get_prop(DID, iid)
            print(iid, "->", value, flush=True)
        except Exception as exc:
            print(iid, "ERR", exc, flush=True)
    devices = await svc.device_list()
    for d in devices:
        print(d["did"], "|", d["model"], "|", d["name"])


if __name__ == "__main__":
    asyncio.run(main())
