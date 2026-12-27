"""启动入口：先打 UA 补丁，再跑 xiaogpt。"""
import mi_ua_patch  # noqa: F401  (must be imported before xiaogpt uses miservice)
import llm_all_patch  # noqa: F401  (所有提问都交给大模型)

from xiaogpt.cli import main

if __name__ == "__main__":
    main()
