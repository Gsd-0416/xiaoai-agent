"""不经过音箱，直接测试 agent 问答（含开关灯工具）。"""
import asyncio
import sys

import yaml

import llm_all_patch  # noqa: F401  应用补丁（含 tool loop）
from xiaogpt.bot import Chatbot
from xiaogpt.config import Config


async def main() -> None:
    cfg = Config(**yaml.safe_load(open("config.yaml", encoding="utf-8")))
    bot = Chatbot(cfg)
    query = sys.argv[1] if len(sys.argv) > 1 else "卧室的灯现在开着吗？"
    answer = await bot.ask(query)
    print("ANSWER:", answer)


if __name__ == "__main__":
    asyncio.run(main())
