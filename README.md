# 课序 · 校园作业管家


将零散的课程任务整理为可核对、可执行的清单。自然语言助手通过工具读取与修改 SQLite 数据；新增、完成、调整日期等修改需要界面确认。

## 运行

Python 3.11+，核心 Web 功能只依赖标准库。

```powershell
python app.py
```

打开 http://127.0.0.1:8767 。数据库位于 `data/tasks.sqlite3`，可通过 `COURSE_DB` 更改。默认只监听本机；这是单用户应用，没有面向公网的用户隔离和身份验证。

## 模型配置

使用DeepSeek时，可运行 `python scripts/run_deepseek.py`，在本机终端粘贴密钥（不回显、不写入文件），然后打开 http://127.0.0.1:8768 。当前官方示例模型为 `deepseek-flash`；助手使用非思考模式执行工具循环。2026-12-07已通过真实DeepSeek连接和工具闭环测试，脱敏记录见 `docs/live-model-test.json`。[DeepSeek官方文档](https://api-docs.deepseek.com/)

也可在工作台点击“配置 DeepSeek”，通过密码输入框粘贴密钥。服务仅在本次进程内保存配置，不返回或记录密钥。HTTP 401、402、400/404、429分别提示认证、余额、参数/接口和限流问题；保存成功不能当作连接成功。

设置 `LLM_API_KEY`、`LLM_BASE_URL`（兼容 chat completions 的 API 根路径，含 `/v1`）、`LLM_MODEL` 后重启。也可以在本机网页的“配置 DeepSeek”密码框输入，保存到当前服务进程内存；不写入代码或配置文件。没有密钥时界面明确显示“规则演示模式”，支持“查看作业”“新增作业：标题；截止：2026-12-10”“完成任务 1”，不将规则解析包装成大模型理解。

```powershell
$env:LLM_BASE_URL='https://你的服务地址/v1'
$env:LLM_MODEL='你的模型名'
# 使用本机环境变量配置密钥，不要提交到 GitHub。
python app.py
```

## MCP

`mcp_server.py` 使用官方 Python MCP SDK，工具与 Web 共用同一业务模块。

```powershell
pip install -r requirements-mcp.txt
python mcp_server.py
```

向 MCP 客户端配置 stdio 命令 `python`、参数为 `mcp_server.py` 的绝对路径，环境变量 `COURSE_DB` 指向绝对数据库路径。读取工具可直接调用，修改工具先返回服务端保存的确认单，再通过 `confirm_change` 执行。stdio 不输出普通日志。

## 测试

```powershell
python -m unittest discover -s tests -v
python scripts/check_http.py
```

自动化测试使用临时数据库。`docs/test-results.txt` 保存实际执行的结果；真实模型检查另见 `docs/live-model-test.json`；公网部署尚未验证。

## 交付与过程

- `docs/requirements.md`：需求和验收标准。
- `docs/system-design.md`、`docs/database-design.md`：与实现对应的设计说明。
- `docs/progress.jsonl`：从本次工作实际开始记录的进展，不补造过去的冲刺历史。
- `blog/`：各次作业稿及缺失素材说明。
- `docs/submission-checklist.md`：课程要求和当前完成情况。

公开仓库：https://github.com/Cody-7oo/course-order


### 设计文档

- [软件需求说明书](output/pdf/课序_软件需求说明书.pdf)
- [系统设计说明书](output/pdf/课序_系统设计说明书.pdf)
- [数据库设计说明书](output/pdf/课序_数据库设计说明书.pdf)
- [答辩提纲](docs/defense-outline.md)

