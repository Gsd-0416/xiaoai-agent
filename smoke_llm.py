"""不依赖小爱音箱，单独验证 config.yaml 里的大模型链路是否可用。"""
import asyncio
import pathlib

import yaml

from xiaogpt.bot import Chatbot
from xiaogpt.config import Config


def main() -> None:
    root = pathlib.Path(__file__).parent
    data = yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))
    cfg = Config(**data)
    bot = Chatbot(cfg)
    answer = asyncio.run(bot.ask("用一句话介绍一下你自己"))
    print("ANSWER:", answer)


if __name__ == "__main__":
    main()
