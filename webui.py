"""本机 Web 界面：查看和小爱同学的对话记录。

用法: python webui.py  然后浏览器打开 http://127.0.0.1:8000
只监听本机回环地址，不对外暴露。
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import mi_records

HOST = "127.0.0.1"
PORT = 8000

HTML = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>小爱同学 · 对话记录</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
         background: #f3f4f6; color: #1f2329; }
  header { position: sticky; top: 0; z-index: 2; display: flex; align-items: center; gap: 10px;
           padding: 14px 20px; background: rgba(255,255,255,.92); backdrop-filter: blur(8px);
           border-bottom: 1px solid #e5e6eb; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: #34c759; }
  h1 { font-size: 16px; font-weight: 600; margin: 0; }
  .meta { margin-left: auto; font-size: 12px; color: #8a8f99; }
  main { max-width: 760px; margin: 0 auto; padding: 18px 16px 70px; }
  .item { margin-bottom: 22px; }
  .time { font-size: 12px; color: #9aa0a6; margin: 0 0 6px 2px; }
  .bubble { padding: 10px 14px; border-radius: 14px; margin-bottom: 6px; line-height: 1.55;
            font-size: 14px; white-space: pre-wrap; word-break: break-word; }
  .q { background: #d9f1ff; border-top-right-radius: 4px; margin-left: auto;
       max-width: 85%; width: fit-content; width: -moz-fit-content; }
  .a { background: #fff; border: 1px solid #e5e6eb; border-top-left-radius: 4px;
       max-width: 85%; width: fit-content; width: -moz-fit-content; }
  .who { font-size: 11px; color: #8a8f99; margin-bottom: 3px; }
  .dim { color: #9aa0a6; }
  .empty { text-align: center; color: #9aa0a6; padding: 60px 0; }
</style>
</head>
<body>
<header><span class="dot"></span><h1>小爱同学 · 对话记录</h1><span class="meta" id="meta">加载中…</span></header>
<main id="list"><div class="empty">加载中…</div></main>
<script>
function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>]/g, function (c) {
    return {'&': '&amp;', '<': '&lt;', '>': '&gt;'}[c];
  });
}
function pad(n) { return n < 10 ? '0' + n : '' + n; }
function fmt(ts) {
  var d = new Date(ts * 1000);
  return pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + ' ' +
         pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds());
}
function render(items) {
  var el = document.getElementById('list');
  if (!items.length) { el.innerHTML = '<div class="empty">还没有对话记录</div>'; return; }
  var h = '';
  for (var i = 0; i < items.length; i++) {
    var it = items[i];
    h += '<div class="item"><div class="time">' + fmt(it.time) + '</div>';
    h += '<div class="bubble q">' + esc(it.query) + '</div>';
    if (it.llm) {
      h += '<div class="bubble a"><div class="who">大模型</div>' + esc(it.llm) + '</div>';
    }
    if (it.xiaoai) {
      h += '<div class="bubble a"><div class="who">小爱原生</div>' + esc(it.xiaoai) + '</div>';
    }
    if (!it.llm && !it.xiaoai) {
      h += '<div class="bubble a"><div class="who">小爱原生</div><span class="dim">（没有回答）</span></div>';
    }
    h += '</div>';
  }
  el.innerHTML = h;
}
function load() {
  fetch('/api/chat?limit=40').then(function (r) { return r.json(); }).then(function (data) {
    if (data.error) { document.getElementById('meta').textContent = '出错: ' + data.error; return; }
    render(data.items);
    document.getElementById('meta').textContent =
      '自动刷新 ' + new Date().toLocaleTimeString() + ' · ' + data.items.length + ' 条';
  }).catch(function () {
    document.getElementById('meta').textContent = '加载失败（xiaogpt 还在跑吗？）';
  });
}
load();
setInterval(load, 3000);
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, ctype: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            self._send(200, HTML.encode("utf-8"), "text/html; charset=utf-8")
        elif u.path == "/api/chat":
            qs = parse_qs(u.query)
            try:
                limit = int(qs.get("limit", ["40"])[0])
            except ValueError:
                limit = 40
            try:
                items = mi_records.chat_items(limit)
                body = json.dumps({"items": items}, ensure_ascii=False).encode("utf-8")
                self._send(200, body, "application/json; charset=utf-8")
            except Exception as exc:
                body = json.dumps({"error": str(exc)}, ensure_ascii=False).encode("utf-8")
                self._send(500, body, "application/json; charset=utf-8")
        else:
            self._send(404, b"not found", "text/plain")

    def log_message(self, fmt, *args) -> None:
        pass


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"打开 http://{HOST}:{PORT}  （Ctrl+C 退出）", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
