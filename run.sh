#!/bin/sh
# macOS / Linux 启动脚本（与 run.ps1 等价）
# 用法：./run.sh
# API key：写在 config.yaml 的 api_key，或先 export OPENAI_API_KEY
cd "$(dirname "$0")" || exit 1
exec .venv/bin/python start.py --config config.yaml "$@"
