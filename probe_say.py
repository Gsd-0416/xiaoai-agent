"""通过 MiNA TTS 让音箱直接说一句话，验证语音通道。"""
import asyncio
import os
import sys

from miservice import MiAccount, MiNAService

from agent_config import CONFIG
DEVICE_ID = CONFIG["device_id"]


async def main() -> None:
    text = sys.argv[1] if len(sys.argv) > 1 else "测试测试，这是大模型通过接口发出的声音。"
    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    service = MiNAService(account)
    await service.device_list()
    result = await service.text_to_speech(DEVICE_ID, text)
    print("result:", result)


if __name__ == "__main__":
    asyncio.run(main())
