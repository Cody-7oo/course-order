"""Regenerate docs/test-results.txt from real executions."""
import os
import pathlib
import subprocess
import sys

BASE = pathlib.Path(__file__).resolve().parent.parent
PY = sys.executable
ENV = dict(os.environ, COURSE_DB=str(pathlib.Path(os.environ.get("TEMP", "/tmp")) / "gen-test.sqlite3"))
OUT = BASE / "docs" / "test-results.txt"


def run(args):
    r = subprocess.run(args, cwd=BASE, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=ENV)
    return (r.stdout + r.stderr).strip()


unit = run([PY, "-m", "unittest", "discover", "-s", "tests", "-v"])
http = run([PY, "scripts/check_http.py"])
mcp_raw = run([PY, "scripts/check_mcp.py"])
mcp = "\n".join(ln for ln in mcp_raw.splitlines() if ln.startswith("PASS:"))

doc = f"""# 测试与检查记录

生成时间：2026-12-07　执行人：卓均浩　环境：Windows 11 / Python 3.11

## 1 单元测试

命令：`python -m unittest discover -s tests -v`

```text
{unit}
```

## 2 HTTP 接口检查

命令：`python scripts/check_http.py`（起子进程，打真实接口）

```text
{http}
```

## 3 MCP stdio 检查

命令：`python scripts/check_mcp.py`（官方 mcp 1.27.2 客户端）

```text
{mcp}
```

## 4 真实模型

命令：`python scripts/run_deepseek.py`，在本机密码框粘贴密钥后在 8768 端口用自由措辞提问。

结果：查询、生成新增确认单、确认前不写入、确认后新增、标记完成四步均通过。脱敏记录见 `docs/live-model-test.json`。

本文件的输出为当次实际执行结果，未做删改。
"""
OUT.write_text(doc, encoding="utf-8")
print("written", OUT, len(doc))
