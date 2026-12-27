"""端到端验证：edge-tts 生成 mp3 → 本地 HTTP 托管 → MiNA play_by_url 让音箱播放。"""
import asyncio
import functools
import os
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from miservice import MiAccount, MiNAService
from tetos import get_speaker

from xiaogpt.utils import get_hostname

from agent_config import CONFIG
DEVICE_ID = CONFIG["device_id"]
TEXT = "暗号。这是通过接口直接播报的测试语音，口令是，菠萝蜜。"


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print("[http]", fmt % args, flush=True)


async def main() -> None:
    tmpdir = tempfile.mkdtemp(prefix="xiaogpt-probe-")
    speaker = get_speaker("edge")()
    out = os.path.join(tmpdir, "probe.mp3")
    duration = await speaker.synthesize(TEXT, out, lang="zh-CN-")
    print("duration:", round(duration, 1), "s", flush=True)

    port = 8061
    handler = functools.partial(Handler, directory=tmpdir)
    httpd = ThreadingHTTPServer(("", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    url = f"http://{get_hostname()}:{port}/probe.mp3"
    print("url:", url, flush=True)

    account = MiAccount(None, "", "", token_store=os.path.expanduser("~/.mi.token"))
    service = MiNAService(account)
    await service.device_list()
    ok = await service.play_by_url(DEVICE_ID, url, _type=1)
    print("play_by_url ->", ok, flush=True)
    await asyncio.sleep(max(duration + 3, 8))
    httpd.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
