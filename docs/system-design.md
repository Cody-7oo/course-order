# 课序系统设计说明书

版本 1.0　2026-12-07　卓均浩 3124004227

## 1 引言

系统把任务管理和自然语言工具调用放在一起：界面管清单，助手管输入。服务只监听 127.0.0.1，原型是与实现一致的自绘页面。

术语：MCP 为 Model Context Protocol；CSRF 为跨站请求伪造；JSON 为结构化数据交换格式；确认单为服务端保存的待执行修改。

## 2 总体架构

自顶向下四层：界面、接入、业务、存储。浏览器负责展示与交互；`app.py` 收 HTTP；`agent.py` 调模型并分派工具；`core.py` 校验参数、生成确认单并事务写入 SQLite；`mcp_server.py` 用 stdio 复用 `core.py`。浏览器会话令牌与模型密钥是两回事，分开保存。

```mermaid
flowchart TD
  UI[浏览器工作台] --> HTTP[本机 HTTP 接入 app.py]
  HTTP --> Agent[对话与工具分派 agent.py]
  Agent --> LLM[可配置模型服务]
  HTTP --> Store[业务工具 core.py]
  Agent --> Store
  Host[MCP 客户端] --> MCP[stdio MCP 接入]
  MCP --> Store
  Store --> DB[(SQLite)]
```

四层之间只有一条规矩：**任何写入都必须经过 `Store.propose` 和 `Store.confirm`**，模型、MCP、表单都不例外。

## 3 用例设计

参与者是本机学生和本机 MCP 客户端。

```mermaid
flowchart LR
  U[学生] --> A[查看与搜索任务]
  U --> B[对话查询]
  U --> C[生成修改确认单]
  U --> D[确认执行]
  U --> E[导出清单]
  B -.extend.-> C
```

确认动作不由模型触发。MCP 客户端要走同样的两步，宿主属于本机可信边界，服务端没有机制证明“用户真的看过了”，这一点在设计里明确写出，不当成已解决。

## 4 业务活动

```mermaid
flowchart TD
  A[输入消息或表单] --> B{参数有效?}
  B -- 否 --> E[提示错误]
  B -- 是 --> C{只读请求?}
  C -- 是 --> R[读取并展示]
  C -- 否 --> P[生成 10 分钟确认单]
  P --> U{用户确认?}
  U -- 取消 --> N[不修改任务]
  U -- 确认 --> T{确认单可用?}
  T -- 否 --> E
  T -- 是 --> D[事务更新任务与日志]
  D --> V[刷新界面]
```

## 5 模块与类

```mermaid
classDiagram
 class Store {
  +list_tasks(status)
  +propose(action,payload)
  +confirm(token)
  +overview()
  +history(limit)
  +export_markdown()
 }
 class Handler {
  +do_GET()
  +do_POST()
  +valid_host()
 }
 class Agent {
  <<module>>
  +chat(store,text)
  +model_call(messages)
  +fallback(store,text)
 }
 Handler --> Store
 Handler --> Agent
 Agent --> Store
```

`Store` 是唯一碰数据库的类，持有数据库路径，每次连接在上下文管理器退出时关闭。`Agent` 在实现里是模块而不是类，没有为了画图硬造一个对象。

## 6 时序

```mermaid
sequenceDiagram
 actor U as 学生
 participant B as 浏览器
 participant H as HTTP 接入
 participant A as Agent
 participant S as Store
 participant D as 数据库
 U->>B: 新增一项任务
 B->>H: POST /api/chat
 H->>A: chat()
 A->>S: propose(add, payload)
 S->>D: 保存确认单
 D-->>B: 返回字段与 token
 U->>B: 确认保存
 B->>H: POST /api/confirm
 H->>S: confirm(token)
 S->>D: BEGIN IMMEDIATE + 写任务 + 写审计
 D-->>B: 成功
```

协作图与上面同一场景，编号消息：学生→浏览器(1 输入)；浏览器→接入(1.1 提交)；接入→Agent(1.2 解析)；Agent→Store(1.3 提议)；Store→数据库(1.4 存单)；学生→浏览器(2 确认)；接入→Store(2.1 执行)；Store→数据库(2.2 校验、写任务与日志)。

## 7 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/state` | 清单、统计、当前模式、最近历史、会话令牌 |
| GET | `/api/audit` | 最近 100 条操作记录 |
| GET | `/api/export` | Markdown 清单（`text/markdown`） |
| POST | `/api/propose` | 提交 action 与 payload，返回确认单 |
| POST | `/api/confirm` | 只接收 token |
| POST | `/api/chat` | 提交一句话，返回回复与（可能有的）确认单 |

写接口校验 Host、Origin 和会话令牌。`/api/confirm` 刻意只收 token，避免前端二次提交被篡改的字段。

## 8 算法与边界

- 上下文：只取最近 12 条普通对话，不跨会话共享。
- 工具：白名单两个，模型没有写库的路径，程序从不 `exec` 模型输出。
- 校验：模型给的参数一律经 `Store` 重新校验，日期、长度、编号都不放过。
- 渲染：前端用 `textContent` 建节点，备注与模型回复不按 HTML 执行。
- 并发：`confirm` 用 `BEGIN IMMEDIATE` 拿写锁，避免两个请求同时消费一个 token。

## 9 运行与验证

`python app.py` 起服务，默认 8767；`python scripts/run_deepseek.py` 用 8768 接真实模型。测试用独立临时库，包含单元测试、真实 HTTP 子进程检查、官方 MCP 客户端 stdio 检查，另有真实 DeepSeek 工具闭环记录。公网部署需要另加 HTTPS、鉴权、用户隔离与持久存储，属于范围外。
