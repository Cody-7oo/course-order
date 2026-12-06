# 课序第二次作业——原型设计+概要设计

| 这个作业属于哪个课程 | [计科24级78班](https://edu.cnblogs.com/campus/gdgy/Class78-Grade2024-CS) |
| --- | --- |
| 这个作业要求在哪里 | [第二次团队作业（原型设计+概要设计）](https://edu.cnblogs.com/campus/gdgy/Class78-Grade2024-CS/homework/16785) |
| 这个作业的目标 | 把“收作业清单”这件事拆成界面、接口、表和事务，先画清楚再写代码 |
| 学号 | 3124004227 |
| 团队名称 | 课序（一人独立完成） |
| 成员学号姓名 | 3124004227 卓均浩 |

## 一、概要设计

### 1. 分层

自上而下四层：界面是浏览器里的 HTML/CSS/JavaScript；接入是 `app.py`，收 HTTP、校验 Host 与来源、发会话令牌；业务分两半，`agent.py` 管对话和工具分派，`core.py` 管参数校验、确认单和事务；存储是 `data/tasks.sqlite3` 这个单文件。MCP 客户端从 `mcp_server.py` 经 stdio 进来，落在同一个 `core.py` 上。

```mermaid
flowchart TD
  UI[浏览器工作台 static/] --> HTTP[本机 HTTP 接入 app.py]
  HTTP --> AG[对话与工具分派 agent.py]
  HTTP --> ST[业务工具 core.Store]
  AG --> LLM[兼容 chat completions 的模型服务]
  AG --> ST
  MC[经授权的 MCP 客户端] --> MCP[stdio 接入 mcp_server.py]
  MCP --> ST
  ST --> DB[(SQLite data/tasks.sqlite3)]
```

把业务压在 `core.py` 这一层，Web 和 MCP 就共用一套校验，不会因为入口不同冒出两套规则。

### 2. 用例

参与者两个：本机学生和经授权的 MCP 客户端。后者拿到的是同样的读写工具，但“确认”这一步得它自己向人展示确认单。

```mermaid
flowchart LR
  S([学生])
  M([经授权的 MCP 客户端])
  subgraph 课序
    U1[查看与筛选任务]
    U2[对话查询]
    U3[生成修改确认单]
    U4[确认执行]
    U5[导出清单]
  end
  S --- U1
  S --- U2
  S --- U3
  S --- U4
  S --- U5
  M --- U1
  M --- U3
  M --- U4
  M --- U5
  U2 -.->|extend| U3
```

### 3. 活动

一次修改要过三道门：参数有效、是不是只读、确认单还能不能用。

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
  T -- 是 --> D[事务更新任务与审计]
  D --> V[刷新界面]
```

### 4. 类

实现里只有两个真正意义上的类：`Store` 持有数据库路径和全部业务方法，`Handler` 是 `BaseHTTPRequestHandler` 的子类。`agent.py` 是模块级函数，不是类，所以类图里不画它，只让它在时序图里当参与者，免得图比代码多出不存在的东西。

```mermaid
classDiagram
  class Store {
    -path
    +list_tasks(status)
    +overview()
    +propose(action, payload)
    +confirm(token)
    +history(limit)
    +audit()
    +export_markdown()
  }
  class Handler {
    +do_GET()
    +do_POST()
    +send(status, data, kind)
    +valid_host()
  }
  Handler --> Store : 调用
```

### 5. 时序

新增一项作业的完整往返：

```mermaid
sequenceDiagram
  actor U as 学生
  participant B as 浏览器
  participant H as HTTP 接入
  participant A as agent 模块
  participant S as Store
  participant D as SQLite
  U->>B: 输入“新增作业……截止 2026-12-12”
  B->>H: POST /api/chat
  H->>A: chat(store, text)
  A->>S: propose('add', payload)
  S->>D: 校验后写入 pending
  D-->>B: 返回 token 与字段
  U->>B: 点“确认保存”
  B->>H: POST /api/confirm {token}
  H->>S: confirm(token)
  S->>D: BEGIN IMMEDIATE + 写任务 + used=1 + audit
  D-->>B: 成功，刷新列表与统计
```

### 6. 协作说明

同一场景的协作关系：学生（1 输入）→ 浏览器（1.1 提交）→ 接入（1.2 交给 agent）→ agent（1.3 提议）→ Store（1.4 存单）；确认侧是学生（2 确认）→ 接入（2.1 执行）→ Store（2.2 校验、写任务与日志）。协作图强调谁跟谁说话，时序图强调先后。

## 二、数据库设计

### 1. ER 关系

四张表：任务、待确认、审计、消息。任务与审计在业务上一对多，但库表没有启用外键约束，这点得说清楚，不然看图会以为有 `FOREIGN KEY`。`pending` 可能指向一个还没创建的任务，所以它不带 task 外键。

```mermaid
erDiagram
  TASK ||--o{ AUDIT : has
  TASK {
    integer id PK
    text title
    text course
    text due
    text status
    text notes
    text created_at
    text updated_at
  }
  PENDING {
    text token PK
    text action
    text payload
    text created_at
    text expires_at
    integer used
  }
  AUDIT {
    integer id PK
    text action
    integer task_id
    text detail
    text created_at
  }
  MESSAGE {
    integer id PK
    text role
    text content
    text created_at
  }
```

### 2. 字段与约束

| 表 | 主键 | 字段与约束 | 用途 |
| --- | --- | --- | --- |
| tasks | id INTEGER | title 非空；course 默认空串；due 可空；status 仅 `todo`/`done`（SQL CHECK）；notes 默认空串；两个时间戳非空 | 当前任务事实 |
| pending | token TEXT | action、payload、created_at、expires_at 非空；used 默认 0，用后置 1 | 十分钟内有效的待执行修改 |
| audit | id INTEGER | action、detail、created_at 非空；task_id 可空 | 已成功执行的修改记录 |
| messages | id INTEGER | role、content、created_at 非空 | 最近对话上下文，读取上限 12 条 |

`due` 存 `YYYY-MM-DD`，能直接按字典序比较，“过期”判断就是 `due < today`；时间戳存带 `+08:00` 偏移的 ISO 字符串。标题 1–200 字、课程 0–100 字、备注 0–3000 字在业务层校验，不是 SQL 里的 CHECK，库表级的只有 status 那一个。

### 3. 实体与库表映射

项目不用 ORM，`Store` 走参数化 SQL，`sqlite3.Row` 转成字典：

| 界面/程序对象 | 库表字段 | 转换方式 |
| --- | --- | --- |
| 列表里的 task 对象 `{id,title,course,due,status}` | tasks 同名列 | `dict(row)`，界面用 `textContent` 渲染，不拼 HTML |
| 确认单 `{token,action,label,payload,expires_at}` | pending 的 token/action/payload/expires_at | payload 存 JSON 快照，确认时反序列化，不接收前端重传 |
| 审计条目 `{action,task_id,detail,created_at}` | audit 同名列 | detail 是执行时字段的 JSON |
| 模型消息 `{role,content}` | messages 的 role/content | 取最后 12 条，按 id 正序 |

它不是实体类，只是字典映射，文档里没把它写成 ORM 实体。

### 4. 索引与事务

`tasks(status, due)` 复合索引服务最常用的两种查询：按状态筛、按日期排。列表默认按 `status DESC, due IS NULL, due, id` 排序，筛选参数走绑定变量，不拼字符串。

写路径的事务边界在 `confirm` 里：`BEGIN IMMEDIATE` 先拿写锁，读出 pending 行判断 `used` 和 `expires_at`，再插入或更新任务、标 token 已用、写审计，一起提交。任何一步失败全回滚，不会出现“任务写了但日志没写”这种半成功。数据库开 WAL，连接超时 10 秒，每个连接在上下文管理器退出时关闭——这一条是踩过坑才定下来的。

## 三、原型设计说明

原型就是 `static/` 下能点的那三个文件，不是 Axure 工程，也不是墨刀链接。左侧竖栏三个入口：任务工作台、操作记录、导出清单。主区上方四个数字：待完成、今天截止、逾期、已完成，逾期只算 `status='todo'` 且 `due` 早于今天的，当天截止不算逾期。

![原型：任务工作台](https://img2024.cnblogs.com/blog/3850584/202612/3850584-20261207044021234-400719484.png)

下面是确认单弹层，字段一栏一栏摊开，按钮只有“不保存”和“确认保存”。

![原型：确认单](https://img2024.cnblogs.com/blog/3850584/202612/3850584-20261207044029851-923124539.png)

清单区有“待完成/全部/已完成”三个筛选按钮和一个搜索框，搜索只匹配标题和课程。新增走 `dialog` 表单，字段最大长度和库里一致（标题 200、课程 100、备注 3000），提交按钮写“生成确认单”而不是“保存”——这里我改了两遍，第一版写“保存”，自己点的时候总觉得已经存进去了。确认卡片把标题、课程、截止日期、备注全列出来，下面是确认和取消；取消就把 token 丢掉，什么都不写。

右侧助手区有个模式指示器，显示“模型模式”还是“规则演示模式”，旁边“配置 DeepSeek”的密码框只把密钥送进当前进程内存，保存成功也只提示“已配置，尚未验证连接”。聊天气泡用 `textContent` 建节点，备注里的 `<b>` 不会被当成标签执行。

后台是侧栏的“操作记录”面板，读 `GET /api/audit`，最多 100 条，字段是动作、任务编号、时间和字段快照。这里没有独立管理员角色，没有用户管理，也没有删除任务，因为实现里确实没有——原型阶段把边界标出来，比画一个好看的多用户后台有用。导出清单走 `GET /api/export`，返回 `text/markdown`，表格里的竖线转义成 `\|`、换行压成空格，不然导出的表会散架。

## 四、团队协作记录

团队名称写“课序”，成员只有我一个，所以下面两张表都是按一个人的排法做的。

周计划（W1 起按四阶段排，每阶段一天里能干的量）：

| 周次 | 计划内容 | 产出 |
| --- | --- | --- |
| W1 | 定范围、写需求与验收条件，画用例和活动 | `docs/requirements.md`、用例与活动图 |
| W2 | 建四张表、写 `Store` 的校验与事务，补单元测试 | `core.py`、25 条测试 |
| W3 | 接 HTTP、做工作台界面与确认流程 | `app.py`、`static/` 三个文件 |
| W4 | 接模型工具循环与 MCP，出系统与数据库设计说明书 | `agent.py`、`mcp_server.py`、两份 PDF |

一人四角的分工：

| 角色 | 负责内容 | 主要文件 |
| --- | --- | --- |
| 需求 | 八条功能与验收条件、范围与边界 | `docs/requirements.md` |
| 后端 | 参数校验、确认单生命周期、事务与审计 | `core.py`、`app.py` |
| 前端 | 工作台布局、筛选搜索、确认卡片 | `static/index.html`、`app.js`、`style.css` |
| 测试 | 单元、HTTP 子进程、MCP stdio 三项检查 | `tests/test_core.py`、`scripts/` |

里程碑（时间是仓库里留下的记录，都挤在同一天凌晨）：01:58 把 `core.py` 与 `app.py` 写通，连接的建立和释放收进一个上下文管理器；02:10 到 02:31 MCP 初始化与工具调用跑通，设计文档 PDF 生成，中间还撞上一个认证错误，改成本机密码框才好；02:37 把真实模型的查询、新增确认单、确认写入、标记完成走完。周计划是照依赖顺序排的，实际集中在四十分钟里做完，赶工的代价是后面还得回来补文档。

仓库：https://github.com/Cody-7oo/course-order

设计文档：

- [课序_系统设计说明书](output/pdf/课序_系统设计说明书.pdf)
- [课序_数据库设计说明书](output/pdf/课序_数据库设计说明书.pdf)
