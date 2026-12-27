"""本机私有配置：设备 DID 等敏感信息放用户目录，不进代码仓库。

配置路径：~/.xiaoai-agent/config.json
（可用环境变量 XIAOAI_AGENT_HOME 覆盖该目录）

字段（获取方式见 docs/knowledge-base.md）：
  hardware                 音箱型号，如 L05C
  device_id                小爱音箱的 MiNA deviceID
  speaker_did              小爱音箱的 miotDID
  switch_did               卧室开关的 did
  switch_prop              开关属性 [siid, piid]，默认 [2, 1]
  speaker_tts_action       播报文本的 MIoT action [siid, aiid]，默认 [5, 3]
  speaker_directive_action 执行文本指令的 action [siid, aiid]，默认 [5, 4]
  speaker_stop_action      停止播放的 action [siid, aiid]，默认 [3, 4]
"""
from __future__ import annotations

import json
import os
from pathlib import Path


def _config_dir() -> Path:
    env = os.environ.get("XIAOAI_AGENT_HOME")
    return Path(env).expanduser() if env else Path.home() / ".xiaoai-agent"


CONFIG_PATH = _config_dir() / "config.json"

REQUIRED = ("device_id", "speaker_did", "switch_did")


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        raise RuntimeError(
            f"找不到配置文件 {CONFIG_PATH}。请先按 README / docs/knowledge-base.md 创建它。"
        )
    data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED if not data.get(k)]
    if missing:
        raise RuntimeError(f"{CONFIG_PATH} 缺少字段: {', '.join(missing)}")
    data.setdefault("hardware", "L05C")
    data.setdefault("switch_prop", [2, 1])
    data.setdefault("speaker_tts_action", [5, 3])
    data.setdefault("speaker_directive_action", [5, 4])
    data.setdefault("speaker_stop_action", [3, 4])
    return data


CONFIG = load_config()
