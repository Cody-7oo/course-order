# 课序系统设计说明书

版本：0.1.0；日期：2026-12-07；卓均浩 3124004227。

## 1 引言

系统将任务管理与自然语言工具调用结合。面向单用户课程实践，服务只监听127.0.0.1；原型为自绘的可点击页面，交互与实现一致。MCP指Model Context Protocol；CSRF指跨站请求伪造；JSON为结构化数据交换格式。

## 2 总体架构

自顶向下分为界面、接入、业务、存储四层。HTML/CSS/JavaScript展示工作台；app.py接收HTTP；agent.py调用模型并分派工具；core.py校验参数、生成确认单并事务写入SQLite。mcp_server.py通过stdio复用core.py。浏览器密钥与模型API密钥分离。

```mermaid
flowchart TD
  UI[浏览器工作台] --> HTTP[本机HTTP接入 app.py]
  HTTP --> Agent[对话与工具分派 agent.py]
  Agent --> LLM[可配置模型服务]
  HTTP --> Store[业务工具 core.py]
  Agent --> Store
  Host[MCP客户端] --> MCP[stdio MCP接入]
  MCP --> Store
  Store --> DB[(SQLite)]
```

## 3 用例设计

参与者为本机学生和经授权的MCP客户端。学生读取清单、筛选任务、对话、导出，并确认新增/完成/改期。客户端可请求同样的工具。确认不由模型自行触发；MCP客户端需要展示确认单并获得用户确认。本机MCP宿主仍属于可信边界，服务端没有身份机制来证明用户确实看过确认单。

```plantuml
@startuml
left to right direction
actor 学生
rectangle 课序 {
 usecase "查看与搜索任务" as List
 usecase "对话查询" as Chat
 usecase "生成修改确认单" as Propose
 usecase "确认执行" as Confirm
 usecase "导出清单" as Export
}
学生 --> List
学生 --> Chat
学生 --> Propose
学生 --> Confirm
学生 --> Export
Chat ..> Propose : <<extend>>
@enduml
```

## 4 业务活动

```mermaid
flowchart TD
  A[输入消息或表单] --> B{参数有效?}
  B -- 否 --> E[提示错误]
  B -- 是 --> C{只读请求?}
  C -- 是 --> R[读取并展示]
  C -- 否 --> P[生成10分钟确认单]
  P --> U{用户确认?}
  U -- 取消 --> N[不修改任务]
  U -- 确认 --> T{确认单可用?}
  T -- 否 --> E
  T -- 是 --> D[事务更新任务与日志]
  D --> V[刷新界面]
```

## 5 类与模块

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

Agent在实现中是模块，没有单独的Agent类。Store持有数据库路径，每次连接在上下文管理器结束时关闭。

## 6 时序与协作

```mermaid
sequenceDiagram
 actor U as 学生
 participant B as 浏览器
 participant H as HTTP接入
 participant A as Agent
 participant S as Store
 participant D as 数据库
 U->>B: 新增一项任务
 B->>H: POST /api/chat
 H->>A: chat()
 A->>S: propose(add,payload)
 S->>D: 保存确认单
 D-->>B: 经上层返回字段与token
 U->>B: 确认保存
 B->>H: POST /api/confirm
 H->>S: confirm(token)
 S->>D: BEGIN IMMEDIATE + 更新 + audit
 D-->>B: 成功结果
```

协作图以编号消息描述同一场景：学生→浏览器(1输入)；浏览器→接入(1.1提交)；接入→Agent(1.2解析)；Agent→Store(1.3提议)；Store→数据库(1.4存单)；学生→浏览器(2确认)；接入→Store(2.1执行)；Store→数据库(2.2校验、写任务及日志)。通信图与上面的时序图描述同一场景，可导入专用建模工具复现。

## 7 接口

GET /api/state返回清单、统计、模式、历史和会话令牌；GET /api/audit返回100条以内操作记录；GET /api/export返回Markdown。POST /api/propose提交action/payload；POST /api/confirm只接收token；POST /api/chat接收message。写接口校验Host、Origin和会话令牌。

## 8 算法与边界

助手读取最近12条普通对话，上下文不跨用户共享（当前只有本机单用户）。工具白名单限定为读取任务、提议修改。所有字段由Store再次检查。前端通过textContent创建节点，备注与模型响应不按HTML执行。确认单只能使用一次，数据库事务避免部分成功。模型异常时保留已有确认单供用户核对，不宣称已完成修改。

## 9 运行与验证

Python启动服务后访问本机页面。测试使用独立临时数据库，包含核心单元、真实HTTP子进程检查及真实stdio MCP检查。外部模型调用的单元测试使用mock，不可据此宣称模型在线端到端通过。公网部署前需增加身份验证、HTTPS、用户数据隔离与持久存储方案。
