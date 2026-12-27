"""测试 edge-tts 能否在本机合成中文语音文件。"""
import asyncio
import tempfile

from tetos import get_speaker


async def main() -> None:
    speaker = get_speaker("edge")()
    out = tempfile.mktemp(suffix=".mp3")
    duration = await speaker.synthesize(
        "暗号。这是通过接口直接播报的测试语音，口令是，菠萝蜜。", out, lang="zh-CN-"
    )
    print("duration:", duration, "file:", out)


if __name__ == "__main__":
    asyncio.run(main())
