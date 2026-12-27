"""动态工具：让大模型自己写工具。

工具文件保存在 data/dynamic_tools/<name>.py：

    NAME = "xxx"
    DESCRIPTION = "..."
    PARAMETERS = {...JSON schema...}
    async def run(args: dict) -> str:
        ...

create_tool 调用里写文件并立即加载；之后每次对话（tool calling）都会带上它。
"""
import importlib.util
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TOOLS_DIR = BASE_DIR / "data" / "dynamic_tools"

_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,40}$")


def _load_module(path: Path):
    spec = importlib.util.spec_from_file_location(f"xiaoai_dyn_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_all() -> dict:
    """返回 {name: {name, description, parameters, run, path}}；坏掉的文件跳过。"""
    out: dict = {}
    if not TOOLS_DIR.exists():
        return out
    for p in sorted(TOOLS_DIR.glob("*.py")):
        if p.name.startswith("_"):
            continue
        try:
            mod = _load_module(p)
            name = getattr(mod, "NAME", p.stem)
            out[name] = {
                "name": name,
                "description": getattr(mod, "DESCRIPTION", ""),
                "parameters": getattr(
                    mod, "PARAMETERS", {"type": "object", "properties": {}}
                ),
                "run": getattr(mod, "run"),
                "path": p,
            }
        except Exception:
            continue
    return out


def save_tool(name: str, description: str, parameters, code: str) -> str:
    """把模型写的工具落盘并试加载；返回结果文本（成功/失败原因）。"""
    if not _NAME_RE.match(name or ""):
        return "工具名不合法：需要小写字母开头，字母/数字/下划线，3-40 位"
    if not code or "def run" not in code:
        return "code 里需要定义 async def run(args: dict) -> str"
    content = (
        '"""动态工具（由大模型创建）。"""\n'
        f"NAME = {name!r}\n"
        f"DESCRIPTION = {description!r}\n"
        f"PARAMETERS = {parameters!r}\n\n"
        + code.strip()
        + "\n"
    )
    TOOLS_DIR.mkdir(parents=True, exist_ok=True)
    path = TOOLS_DIR / f"{name}.py"
    path.write_text(content, encoding="utf-8")
    try:
        mod = _load_module(path)
        if not callable(getattr(mod, "run", None)):
            raise ValueError("缺少 async def run(args)")
    except Exception as exc:  # noqa: BLE001
        path.unlink(missing_ok=True)
        return f"工具创建失败（已删除文件）: {exc!r}"
    return f"工具 {name} 已创建并加载，现在可以直接调用它"
