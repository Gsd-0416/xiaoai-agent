# 部署到 Mac mini（或任何 macOS / Linux 机器）

前提：Windows 上的 xiaogpt 已经停掉（**不要两边同时跑，会重复回答**）。

## 1. 装环境

- 可选但推荐：Mac 上打开「系统设置 → 通用 → 共享 → 远程登录」，之后可从 Windows 用 ssh / scp 操作
- 确认 Python 3.12：`python3 --version`；没有就 `brew install python@3.12` 或去 python.org 下载安装包
- 克隆并安装依赖：

      git clone https://github.com/Gsd-0416/xiaoai-agent.git
      cd xiaoai-agent
      python3.12 -m venv .venv
      .venv/bin/pip install -i https://pypi.tuna.tsinghua.edu.cn/simple "xiaogpt[locked]"

## 2. 拷三份本机配置（不进仓库的敏感信息）

| 文件 | 内容 | 放哪 |
|---|---|---|
| `config.yaml` | 小米账号密码、模型配置 | `~/xiaoai-agent/` |
| `~/.xiaoai-agent/config.json` | 设备 DID（device_id / speaker_did / switch_did / humidifier_did） | `~/.xiaoai-agent/` |
| `~/.mi.token` | 小米登录 token | `~/` |

注意：Windows 上 `api_key` 是 `run.ps1` 从 `~/.codex/config.toml` 注入的；**Mac 上没有这个文件**，
请在 `config.yaml` 里把 `api_key` 填上（或者启动前 `export OPENAI_API_KEY=...`）。

在 Windows 上 scp（Mac 开了远程登录才可用）：

      # 先在 Mac 上建目录： mkdir -p ~/.xiaoai-agent
      scp D:\小爱同学升级\config.yaml <mac用户名>@192.168.31.144:~/xiaoai-agent/
      scp "$env:USERPROFILE\.xiaoai-agent\config.json" <mac用户名>@192.168.31.144:~/.xiaoai-agent/
      scp "$env:USERPROFILE\.mi.token" <mac用户名>@192.168.31.144:~/

（也可以微信 / AirDrop 传过去，放到对应位置。）

## 3. 启动

      cd ~/xiaoai-agent
      chmod +x run.sh webui.sh
      ./run.sh

看到 `Running xiaogpt now...` 就成了。

网页界面：`./webui.sh` → Mac 本机 http://127.0.0.1:8000；
Windows 想看：`ssh -L 8000:127.0.0.1:8000 <mac用户名>@192.168.31.144` 然后浏览器开 http://127.0.0.1:8000，
或者把 webui.py 的 HOST 改成 0.0.0.0 直接访问 http://192.168.31.144:8000（局域网可见）。

## 4. 常驻 / 开机自启

方式 A（临时）：

      nohup ./run.sh > ~/xiaoai.log 2>&1 &

方式 B（launchd，推荐）：把 `deploy/com.xiaoai.agent.plist` 里的 `YOUR_MAC_USERNAME` 换成你的用户名，
复制到 `~/Library/LaunchAgents/`，然后：

      launchctl load -w ~/Library/LaunchAgents/com.xiaoai.agent.plist

日志在 `/tmp/xiaoai-agent.log`。

Mac 别休眠：系统设置 → 锁定屏幕 / 电源 里把自动睡眠关掉，或终端 `caffeinate -i &`。

## 5. 想带过去的本地数据（可选）

`data/agent_memory.md`（长期记忆）、`data/chat_log.jsonl`（问答日志）、`data/dynamic_tools/`（模型自己写的工具）
——不拷的话新机器从零开始。
