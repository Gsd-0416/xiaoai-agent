# 知识库：敏感信息怎么获取、放哪里

这个项目把「敏感信息」都放在本机，不会提交到 GitHub 仓库。

## 一览

| 信息 | 用途 | 放在哪里 | 怎么获取 |
|---|---|---|---|
| 小米账号 + 密码 | 登录小米云（xiaogpt / miservice 用） | config.yaml 的 account / password | 米家 App 的登录账号（手机号/邮箱/小米ID）和密码 |
| 小米登录 token | 云端接口鉴权，自动续期 | ~/.mi.token（自动生成） | 首次运行 run.ps1 按提示输入短信/邮箱验证码后自动保存 |
| device_id | 小爱音箱的 MiNA deviceID | ~/.xiaoai-agent/config.json | `miservice mina` 输出第一列 |
| speaker_did | 小爱音箱的 miotDID（MIoT 指令用） | 同上 | `miservice mina` 输出第二列 |
| switch_did | 卧室开关的 did | 同上 | `miservice list` 里的 did（model 是 xiaomi.switch.w1） |
| switch_prop | 开关属性 [siid, piid] | 同上（默认 [2, 1]） | `miservice spec xiaomi.switch.w1` → Switch → Switch Status 的 iid 1 |
| humidifier_did | 加湿器的 did（可选） | 同上 | `miservice list` 里 model 是 deerma.humidifier.jsqs 的那台 |
| DeepSeek API Key | 调用大模型 | config.yaml 的 api_key，或环境变量 OPENAI_API_KEY | 阿里云百炼控制台 → API-KEY（用 DeepSeek 官方 key 就改 api_base） |

## 步骤

### 0. 安装依赖

    python -m venv .venv
    .\.venv\Scripts\pip install "xiaogpt[locked]"

### 1. 拿到 device_id / speaker_did / switch_did

先设置小米账号环境变量（miservice 用）：

    $env:MI_USER = "你的小米账号"
    $env:MI_PASS = "你的密码"
    .\.venv\Scripts\miservice.exe mina

输出类似：

    <deviceID>    <miotDID>    <名字>    L05C

第一列是 device_id，第二列是 speaker_did。

再看设备列表：

    .\.venv\Scripts\miservice.exe list

找到你的开关设备（model 形如 xiaomi.switch.w1），它的 did 就是 switch_did。

### 2. 写 ~/.xiaoai-agent/config.json

Windows 上是 C:\Users\<用户名>\.xiaoai-agent\config.json：

    {
      "hardware": "L05C",
      "device_id": "……",
      "speaker_did": "……",
      "switch_did": "……",
      "switch_prop": [2, 1]
  ,"humidifier_did": "……"
    }

其余字段有默认值（speaker_tts_action 等），可以不写。

### 3. 写 config.yaml

复制 config.example.yaml 为 config.yaml，填入：

- account / password（小米账号）
- model / api_base / api_format / api_key（大模型）

### 4. 运行

    .\run.ps1

首次登录要输入验证码，成功后 token 自动存到 ~/.mi.token。

## 注意

以上文件都已被 .gitignore 排除（config.yaml、.venv、data、.mi.token），不要手动加进 git。
data/ 里是长期记忆（agent_memory.md）和问答日志（chat_log.jsonl），属于个人内容，也不进仓库。
忘记/泄露 token：修改小米账号密码，或删掉 ~/.mi.token 重新登录。
小米服务器时间戳比本机慢约 75 秒（写 xiaoai_ask 时踩到的坑，改时间相关逻辑时留意）。
