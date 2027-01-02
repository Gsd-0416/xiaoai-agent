"""小爱同学 Agent 控制台 —— macOS 桌面应用。

四个标签页：工具 / 会话记录 / 账号信息 / 小米设备。
用法：.venv/bin/python app.py   （或双击 /Applications/XiaoAiAgent.app）
"""
import asyncio
import datetime
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk

BASE = Path(__file__).resolve().parent


def _load_yaml():
    try:
        import yaml
        return yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("小爱同学 Agent 控制台")
        self.geometry("960x680")
        self.minsize(720, 480)
        self._build()

    def _build(self):
        top = ttk.Frame(self, padding=(10, 8))
        top.pack(fill="x")
        ttk.Label(top, text="小爱同学 Agent 控制台", font=("Helvetica", 15, "bold")).pack(side="left")
        ttk.Button(top, text="刷新", command=self.refresh_all).pack(side="right")
        self.status = ttk.Label(top, text="")
        self.status.pack(side="right", padx=10)

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        f1 = ttk.Frame(self.nb)
        self.nb.add(f1, text=" 工具 ")
        self.tools_tree = ttk.Treeview(f1, columns=("name", "desc"), show="headings")
        self.tools_tree.heading("name", text="工具名")
        self.tools_tree.heading("desc", text="说明")
        self.tools_tree.column("name", width=190, anchor="w")
        self.tools_tree.column("desc", width=700, anchor="w")
        sb1 = ttk.Scrollbar(f1, orient="vertical", command=self.tools_tree.yview)
        self.tools_tree.configure(yscrollcommand=sb1.set)
        self.tools_tree.pack(side="left", fill="both", expand=True)
        sb1.pack(side="right", fill="y")

        f2 = ttk.Frame(self.nb)
        self.nb.add(f2, text=" 会话记录 ")
        self.records_text = tk.Text(f2, wrap="word", state="disabled", padx=10, pady=8)
        sb2 = ttk.Scrollbar(f2, orient="vertical", command=self.records_text.yview)
        self.records_text.configure(yscrollcommand=sb2.set)
        self.records_text.pack(side="left", fill="both", expand=True)
        sb2.pack(side="right", fill="y")
        self.records_text.tag_configure("q", font=("Helvetica", 13, "bold"))
        self.records_text.tag_configure("a", font=("Helvetica", 13))
        self.records_text.tag_configure("t", foreground="#888888")

        f3 = ttk.Frame(self.nb)
        self.nb.add(f3, text=" 账号信息 ")
        self.account_text = tk.Text(f3, wrap="word", state="disabled", padx=10, pady=8)
        self.account_text.pack(fill="both", expand=True)

        f4 = ttk.Frame(self.nb)
        self.nb.add(f4, text=" 小米设备 ")
        self.dev_tree = ttk.Treeview(f4, columns=("did", "model", "name", "online"), show="headings")
        for c, t, w in (("did", "DID", 130), ("model", "型号", 220), ("name", "名称", 300), ("online", "状态", 70)):
            self.dev_tree.heading(c, text=t)
            self.dev_tree.column(c, width=w, anchor="w")
        sb4 = ttk.Scrollbar(f4, orient="vertical", command=self.dev_tree.yview)
        self.dev_tree.configure(yscrollcommand=sb4.set)
        self.dev_tree.pack(side="left", fill="both", expand=True)
        sb4.pack(side="right", fill="y")

    def refresh_all(self):
        self.status.config(text="刷新中…")
        self.update_idletasks()
        self.load_tools()
        self.load_records()
        self.load_account()
        self.load_devices()
        self.status.config(text="更新于 " + datetime.datetime.now().strftime("%H:%M:%S"))

    def load_tools(self):
        self.tools_tree.delete(*self.tools_tree.get_children())
        try:
            import agent_tools
            for t in list(agent_tools.TOOLS):
                desc = " ".join((t.description or "").split())
                self.tools_tree.insert("", "end", values=(t.name, desc))
        except Exception as exc:
            self.tools_tree.insert("", "end", values=("加载失败", str(exc)))

    def load_records(self):
        w = self.records_text
        w.config(state="normal")
        w.delete("1.0", "end")
        try:
            import mi_records
            items = mi_records.chat_items(50)
            if not items:
                w.insert("end", "还没有对话记录\n")
            for it in items:
                ts = datetime.datetime.fromtimestamp(it["time"]).strftime("%m-%d %H:%M:%S")
                w.insert("end", ts + "\n", "t")
                w.insert("end", "用户：" + str(it.get("query") or "") + "\n", "q")
                if it.get("llm"):
                    w.insert("end", "大模型：" + it["llm"] + "\n", "a")
                if it.get("xiaoai"):
                    w.insert("end", "小爱原生：" + it["xiaoai"] + "\n", "a")
                w.insert("end", "\n")
        except Exception as exc:
            w.insert("end", "加载失败: " + str(exc) + "\n")
        w.config(state="disabled")
        w.yview_moveto(0.0)

    def load_account(self):
        cfg = _load_yaml()
        lines = []
        lines.append("小米账号：" + str(cfg.get("account") or "（未配置）"))
        tok = Path.home() / ".mi.token"
        if tok.exists():
            mt = datetime.datetime.fromtimestamp(tok.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
            lines.append("登录 token：已保存（ " + mt + " 更新 ）")
        else:
            lines.append("登录 token：缺失（运行 xiaogpt 登录一次即可）")
        lines.append("大模型：" + str(cfg.get("model") or ""))
        lines.append("API 地址：" + str(cfg.get("api_base") or ""))
        lines.append("提示词：" + str(cfg.get("prompt") or ""))
        lines.append("")
        try:
            import agent_memory
            st = agent_memory.load()
            lines.append(
                "长期记忆：" + str(len(st.get("messages", []))) + " 条消息，约 "
                + str(agent_memory.total_tokens(st)) + " tokens"
            )
            s = (st.get("summary") or "").strip()
            if s:
                lines.append("摘要：" + s[:300])
        except Exception as exc:
            lines.append("长期记忆：读取失败 " + str(exc))
        try:
            import dynamic_tools
            dyn = dynamic_tools.load_all()
            lines.append("动态工具（模型自己写的）：" + (", ".join(dyn) if dyn else "（无）"))
        except Exception as exc:
            lines.append("动态工具：读取失败 " + str(exc))
        self.account_text.config(state="normal")
        self.account_text.delete("1.0", "end")
        self.account_text.insert("end", "\n".join(lines) + "\n")
        self.account_text.config(state="disabled")

    def load_devices(self):
        self.dev_tree.delete(*self.dev_tree.get_children())
        try:
            import agent_tools
            svc = agent_tools._get_service()
            devs = asyncio.run(svc.device_list("full"))
            for d in devs or []:
                self.dev_tree.insert("", "end", values=(
                    str(d.get("did", "")),
                    str(d.get("model", "")),
                    str(d.get("name", "")),
                    "在线" if d.get("isOnline") else "离线",
                ))
        except Exception as exc:
            self.dev_tree.insert("", "end", values=("加载失败", str(exc), "", ""))


def _check():
    import agent_tools
    import mi_records
    print("tools:", len(agent_tools.TOOLS))
    print("records:", len(mi_records.chat_items(5)))
    svc = agent_tools._get_service()
    devs = asyncio.run(svc.device_list("full"))
    print("devices:", len(devs))
    for d in devs[:3]:
        print("  ", d.get("did"), d.get("model"), d.get("name"), d.get("isOnline"))


if __name__ == "__main__":
    if "--check" in sys.argv:
        _check()
        raise SystemExit(0)
    app = App()
    app.refresh_all()
    app.mainloop()

