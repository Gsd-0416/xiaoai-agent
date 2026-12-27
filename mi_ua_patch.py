"""miservice 的 iOS UA 已被小米云拉黑（-127 client withdraw），换成 Android 指纹。

参考：xiaomi-home-mcp PR #1（2026-11 起 micloud 用的 Android 指纹可以正常访问 xiaomiio）。
在被 xiaogpt 使用前 import 本模块即可生效。
"""
import secrets
import string

import miservice.miaccount as _miaccount
import miservice.miioservice as _miioservice

_AGENT_ID = "".join(secrets.choice("0123456789ABCDEF") for _ in range(40))
_CLIENT_ID = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(6))

_ANDROID_UA = (
    f"Android-7.1.1-1.0.0-ONEPLUS A3010-136-{_AGENT_ID} "
    "APP/xiaomi.smarthome APPV/62830"
)

if not _miaccount.UA_MIIO.startswith("Android-"):
    _miaccount.UA_MIIO = _ANDROID_UA
    _miioservice.UA_MIIO = _ANDROID_UA
