"""列出 MiNA（小爱）设备，用于拿到 L05C 的 deviceId / miotDID / hardware。"""
import asyncio
import os

from miservice import MiAccount, MiNAService


async def main() -> None:
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    service = MiNAService(account)
    devices = await service.device_list()
    for d in devices or []:
        print(d.get("deviceID"), "|", d.get("miotDID"), "|", d.get("name"), "|", d.get("hardware"))


if __name__ == "__main__":
    asyncio.run(main())
