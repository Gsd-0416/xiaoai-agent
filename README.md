# 小爱音箱 L05C → DeepSeek Agent

把「小爱音箱 Play 增强版（L05C）」接入大模型（DeepSeek / 阿里云百炼），再手搓一个 agent：工具调用、长期记忆、状态播报、对话记录页面。

> ⚠️ 非官方项目。改造音箱可能违反小米的服务条款，风险自担，仅供学习交流。

## 它能做什么

- 任何提问都交给大模型回答（不需要「请 / 帮我」开头）
- 工具调用：开关卧室的灯、查灯的状态、让小爱原生执行指令（打开QQ音乐等）、向小爱原生提问并拿回它的回答
- 长期记忆：data/agent_memory.md（Markdown，可直接编辑）；上下文上限 100 万 token，用到 50% 自动压缩成摘要
- 语音播报状态：思考时说「让我想想。」，调工具时说「正在关闭卧室的灯。」
- 打断小爱原生回答（MIoT 3-4 stop），避免「原生说完大模型又说」
- 持续对话：说「开始持续对话」后可直接说话，8 秒没新问题会自动补唤醒
- 本机网页 http://127.0.0.1:8000 看对话记录（每 3 秒自动刷新）

## 工具（大模型可调用）

| 工具名 | 作用 | 对音箱说（例子） |
|---|---|---|
| `bedroom_light` | 开 / 关卧室的灯（MIoT 写开关属性） | 「把卧室的灯关掉」「打开卧室的灯」 |
| `bedroom_light_state` | 查卧室的灯现在开着还是关着 | 「卧室的灯开着吗」 |
| `xiaoai_command` | 让小爱原生执行一条语音指令（MIoT 5-4 文本指令） | 「打开QQ音乐」「播放周杰伦的歌」「定个7点的闹钟」 |
| `xiaoai_ask` | 向小爱原生提问并拿回回答（5-4 提问 + 读云端记录） | 「现在播放的是什么歌」「今天天气怎么样」 |
| `humidifier_power` | 开 / 关加湿器（MIoT 写 2-1） | 「把加湿器关掉」「打开加湿器」 |
| `humidifier_status` | 查加湿器状态（开关 / 当前湿度 / 室温 / 目标湿度 / 风速） | 「加湿器现在湿度多少」 |
| `humidifier_set` | 设目标湿度（40-80）/ 风速（1-3 挡，4=恒湿） | 「湿度设到 50」「加湿器开到三挡」 |
| `miot_devices` | 列出账号下所有设备（did / model / name） | 「家里有哪些设备」 |
| `miot_spec` | 查某设备型号的 MIoT 规格（服务 / 属性 / 动作的 siid、piid） | 模型写新工具前自用 |
| `create_tool` | 模型自己写一个新工具（存 data/dynamic_tools/，立即生效） | 「把电视开关做成工具」 |

模型会根据你的话自己决定调用哪个工具；调工具时会语音播报「正在…」。工具定义在 `agent_tools.py`，换设备就改 `agent_config.py` 读的 DID。

## 自我学习（自造工具）

遇到现有工具做不到的设备操作，模型可以自己学：

1. `miot_devices` 看家里有哪些设备
2. `miot_spec` 查这个型号的 MIoT 规格（属性 / 动作的 siid、piid）
3. `create_tool` 写一个 Python 工具（`async def run(args) -> str`），保存到 `data/dynamic_tools/`，**当场生效**
4. 调用它；失败了就再 `create_tool` 同名覆盖，改到能用为止

动态工具只存在本机 `data/dynamic_tools/`（已被 .gitignore 排除），不会进仓库。
注意：这是让模型执行自己写的 Python 代码，请自行评估风险。

## 目录结构

| 文件 | 作用 |
|---|---|
| start.py | 启动入口：打补丁 → xiaogpt |
| llm_all_patch.py | 核心补丁：全量走大模型、agent loop、记忆、播报、打断原生、补唤醒 |
| agent_tools.py | 大模型可调用的工具（bedroom_light、bedroom_light_state、xiaoai_command、xiaoai_ask） |
| agent_memory.py | 长期记忆读写 + 上下文估算 / 压缩判断 |
| agent_config.py | 从 ~/.xiaoai-agent/config.json 读设备 DID 等私有信息 |
| mi_ua_patch.py | 换掉 miservice 的 iOS UA（小米云 2026-11 起返回 -127 client withdraw） |
| mi_records.py | 拉小米云端对话记录 + 合并本地问答日志 |
| webui.py | 本机网页界面 |
| show_records.py | 终端查看对话记录 |
| config.yaml / config.example.yaml | xiaogpt 配置（账号、模型、提示词等） |
| run.ps1 | 启动脚本（注入 OPENAI_API_KEY 后跑 start.py） |
| run.sh / webui.sh | macOS / Linux 的启动脚本 |
| docs/deploy-mac.md | 部署到 Mac mini 的步骤 |
| app.py | macOS 桌面应用（工具 / 会话记录 / 账号信息 / 小米设备） |
| deploy/make_app.sh | 生成 /Applications/XiaoAiAgent.app |
| deploy/com.xiaoai.agent.plist | macOS launchd 常驻配置模板 |
| docs/knowledge-base.md | 敏感信息怎么获取、放哪里 |
| probe_*.py / smoke_*.py / set_volume.py | 诊断与测试的小脚本 |

## 快速开始

1. **环境**：Python 3.12（脚本是 PowerShell，Windows 上用；其它系统请自行改成 bash 命令）
2. **克隆并安装依赖**

       git clone <仓库地址>
       cd xiaoai-agent
       python -m venv .venv
       .\.venv\Scripts\pip install "xiaogpt[locked]"

3. **配置敏感信息**：按 [docs/knowledge-base.md](docs/knowledge-base.md) 获取并写入
   `~/.xiaoai-agent/config.json`（设备 DID）和 `config.yaml`（小米账号、模型 key）
4. **启动**

       .\run.ps1                              # xiaogpt（带全部补丁）
       .venv\Scripts\python.exe webui.py      # 网页界面（可选）

5. **使用**：正常跟音箱说话即可；「开始持续对话」进入连续对话，「结束持续对话」退出。

## 敏感信息

仓库里**不包含**任何账号、token、设备 DID、API Key。所有敏感信息都在本机：

- `~/.xiaoai-agent/config.json` —— 设备 DID
- `config.yaml` —— 小米账号密码、模型 API key（已被 .gitignore 排除）
- `~/.mi.token` —— 小米登录 token（自动生成）
- `data/` —— 长期记忆和聊天日志（个人内容，不进仓库）

获取方式见 [docs/knowledge-base.md](docs/knowledge-base.md)。

## 记忆系统

| 文件 | 作用 |
|---|---|
| `data/agent_memory.md` | 会话记忆：最近 20 轮 + 摘要；到 100 万 token 的 50% 或 200 条时自动压缩 |
| `data/memory/daily/YYYY-MM-DD.md` | 每日会话总结（每天 00:00 后自动生成） |
| `data/memory/entities.md` | 实体关系：家人 / 宠物 / 设备 / 偏好 |
| `data/memory/index.md` | 记忆索引 |

每天 00:00 之后 xiaogpt 进程里的定时任务会把「昨天」的对话总结成 daily 文档，再更新实体关系与索引。
数据来自 chat_log + 云端记录（xiaogpt 当时没接住的也能补回来）。

模型在 system prompt 里能拿到 `entities.md` + `index.md`，还可以用 `memory_search` 工具搜。
手动跑：`.venv/bin/python memory_manager.py summarize|entities|index|all|search KEYWORD`

## 说明 / 已知坑

- 只适配 L05C（小爱音箱 Play 增强版）：L05C 不支持 ubus 的 TTS、player_get_status 恒为 2、查不到播放状态，所以用 MIoT 的 5-3 播报、3-4 打断、5-4 直达指令；其它型号需要在 agent_config 里改对应 action。
- 小米云 2026-11 起把旧的 iOS UA 判成 client withdraw（-127），mi_ua_patch.py 换成了 Android 指纹（参考 xiaomi-home-mcp PR #1）。
 - 小米服务器的时间戳比本机慢（实测从几十秒到十几分钟——音箱时钟会漂），所以 xiaoai_ask 用「发指令前最新记录的 time」当基准；xiaogpt 的 last_timestamp 也在启动时改成用云端最新记录时间。
 - L05C 没有官方的连续对话开关；持续对话靠每 8 秒补发一次唤醒指令（会说「在呢」）。
