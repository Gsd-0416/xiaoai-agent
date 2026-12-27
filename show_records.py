"""在终端里查看小爱音箱最近的对话记录（云端记录 + 大模型问答）。

用法: python show_records.py [条数]
"""
import datetime
import sys

import mi_records


def main() -> None:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    for it in reversed(mi_records.chat_items(limit)):
        ts = datetime.datetime.fromtimestamp(it["time"]).strftime("%m-%d %H:%M:%S")
        print(f"[{ts}] 问: {it['query']}")
        if it.get("llm"):
            print(f"           大模型: {it['llm']}")
        if it.get("xiaoai"):
            print(f"           小爱原生: {it['xiaoai']}")
        if not it.get("llm") and not it.get("xiaoai"):
            print("           答: (无)")


if __name__ == "__main__":
    main()
