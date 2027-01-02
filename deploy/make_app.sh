#!/bin/bash
# 在 macOS 上创建 /Applications/XiaoAiAgent.app（双击打开小爱 Agent 控制台）
set -e
APP=/Applications/XiaoAiAgent.app
HERE="$(cd "$(dirname "$0")/.." && pwd)"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS"
cat > "$APP/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>XiaoAiAgent</string>
  <key>CFBundleDisplayName</key><string>小爱 Agent 控制台</string>
  <key>CFBundleIdentifier</key><string>com.gsd.xiaoaiagent</string>
  <key>CFBundleVersion</key><string>1.0</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleExecutable</key><string>XiaoAiAgent</string>
  <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
PLIST
cat > "$APP/Contents/MacOS/XiaoAiAgent" <<EOF
#!/bin/bash
cd "$HERE"
exec "$HERE/.venv/bin/python" "$HERE/app.py"
EOF
chmod +x "$APP/Contents/MacOS/XiaoAiAgent"
echo "created $APP"
