# 课序 · 校园作业管家

卓均浩　3124004227　广东工业大学计算机学院 计科24级78班　软件工程课程项目

把散在各处的课程任务收进一张能查、能改、改得有据可查的清单。自然语言说一句，助手提出改动，人核对确认后才写进数据库。

## 现在能做什么

- 清单：新增、完成、改期；按状态筛选，按标题或课程搜索。
- 确认单：所有写操作先生成一张十分钟有效、只能使用一次的确认单，核对字段后点“确认保存”才落库。
- 留痕：任务变更与审计日志同一个事务写入，操作记录可查最近 100 条。
- 导出：一键导出 Markdown 表格，竖线和换行做了转义。
- 助手：兼容 chat completions 的模型接口，工具白名单只有 `list_tasks`（只读）和 `propose_change`（只生成确认单）。
- 接入：MCP stdio 服务复用同一套业务方法，Web 与 MCP 的行为一致。

## 目录

```
app.py            本机 HTTP 服务与路由
core.py           业务模块 Store：校验、确认单、事务、导出
agent.py          模型调用与工具分派，模型不可用时退回规则演示
mcp_server.py     MCP stdio 服务
static/           前端（HTML / CSS / 原生 JS）
tests/            单元测试
scripts/          检查脚本、图表与文档生成、录屏与剪辑
prototype/        可点击交互原型（7 屏）
docs/             需求、系统设计、数据库设计、进展记录、图
output/           PDF 说明书、答辩 PPT、冲刺 vlog
blog/             五次作业的博客稿
```

## 运行

Python 3.11+，核心 Web 功能只依赖标准库。

```powershell
python app.py
```

打开 http://127.0.0.1:8767 。数据库默认在 `data/tasks.sqlite3`，可用环境变量 `COURSE_DB` 改路径。只监听本机；这是单用户应用，没有面向公网的用户隔离与身份验证。

## 接入模型

```powershell
python scripts/run_deepseek.py
```

脚本在本机终端提示粘贴密钥（不回显、不写入文件），随后在 http://127.0.0.1:8768 启动服务。也可以在工作台点“配置 DeepSeek”，通过密码框写入当前进程内存，进程结束即失效。

没有密钥时界面明确显示“规则演示模式”，只接受固定格式（`查看作业`、`新增作业：标题；截止：2026-12-10`、`完成任务 1`），用于验证录入与确认流程。

HTTP 401 / 402 / 404 / 429 分别提示认证、余额、参数与限流问题；保存成功不等于连接成功。

## MCP

```powershell
pip install -r requirements-mcp.txt
python mcp_server.py
```

向 MCP 客户端配置 stdio 命令 `python`、参数为 `mcp_server.py` 的绝对路径，环境变量 `COURSE_DB` 指向绝对数据库路径。读取工具直接返回；修改工具先返回确认单，再通过 `confirm_change` 执行。stdio 不输出普通日志。

## 测试

```powershell
python -m unittest discover -s tests -v
python scripts/check_http.py
python scripts/check_mcp.py
```

25 项单元测试覆盖参数校验、非法日期、任务不存在、确认单过期与重放、导出转义、事务与重启持久化。测试使用临时数据库，`docs/test-results.txt` 是实际执行输出。

## 原型与交付物

- 交互原型：[prototype/index.html](prototype/index.html)（浏览器直接打开，顶部可切换 7 个界面、开关标注）
- [软件需求说明书](output/pdf/课序_软件需求说明书.pdf)
- [系统设计说明书](output/pdf/课序_系统设计说明书.pdf)
- [数据库设计说明书](output/pdf/课序_数据库设计说明书.pdf)
- [答辩 PPT](output/课序_答辩PPT.pptx)
- [Alpha 冲刺 vlog](output/vlog/课序_冲刺vlog.mp4)（2 分 54 秒，含字幕）

## 设计上的两个取舍

1. **写入必须过一次确认单。** 模型最容易错的是日期，听错一个截止日期比多问一次麻烦得多。所以工具白名单里没有“直接写”，只有“提出改动”；确认单存服务端，token 一次性、十分钟过期。
2. **不用 Web 框架。** 规模只有四张表、六个接口，标准库够用，少一层依赖也少一处讲不清的地方。代价是路由、静态文件、错误处理都要自己写。

## 已知不足

- 单用户、本机运行，没有登录与数据隔离，没有公网部署。
- 没有提醒推送（需要常驻进程，本期砍掉）。
- 界面只做了桌面宽度，没有适配移动端。
- 原型是手写可点击版，交互能走查，但不是墨刀 / Axure 的交付格式。

## 相关链接

- 技术博客：https://www.cnblogs.com/Cody-7oo
- 个人主页仓库：https://github.com/Cody-7oo/Cody-7oo
- 本项目：https://github.com/Cody-7oo/course-order

## 过程记录

`docs/progress.jsonl` 记录每次实际工作的开始时间、完成项、阻塞与对应提交；提交历史与它一一对应。
