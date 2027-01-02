#!/bin/sh
# macOS / Linux 启动网页界面
cd "$(dirname "$0")" || exit 1
exec .venv/bin/python webui.py "$@"
