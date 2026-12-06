# 课序数据库设计说明书

版本 1.0　2026-12-07　卓均浩 3124004227

## 1 范围与环境

Python 标准库 `sqlite3`，单用户本地库文件 `data/tasks.sqlite3`（可用 `COURSE_DB` 改路径）。WAL 日志模式，连接超时 10 秒。每次业务操作通过上下文管理器创建连接、提交或回滚、最后关闭。数据库文件与密钥都不进仓库。

## 2 概念模型

四张表各管一件事：

- **tasks**——任务本体。
- **pending**——待确认的修改，`payload` 是校验后的 JSON 快照。
- **audit**——已成功执行的操作，只追加。
- **messages**——对话文本，给模型做上下文。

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

Task 与 Audit 在业务上是一对多，数据库里没有启用外键约束——单用户工具，用不上级联，也不希望误删带走一片记录。Pending 可能指向一个还不存在的任务（新增场景），所以它不带 task 外键。Message 独立存放，模型的工具调用过程不塞进普通会话表。

## 3 关系模型与字段

| 表 | 主键 | 关键字段与约束 | 用途 |
| --- | --- | --- | --- |
| tasks | id INTEGER | title 非空；course 默认空串；due 可空；status 限定 `todo`/`done`（CHECK）；notes 默认空串；created_at、updated_at 非空 | 当前任务 |
| pending | token TEXT | action 限 add/complete/reschedule；payload、created_at、expires_at 非空；used 默认 0 | 十分钟确认单 |
| audit | id INTEGER | action、detail、created_at 非空；task_id 可空 | 修改追踪 |
| messages | id INTEGER | role、content、created_at 非空 | 最近对话 |

`due` 存 `YYYY-MM-DD`，可以直接按字典序比较和排序；时间戳存带 `+08:00` 的 ISO 字符串。标题长度、日期有效性、编号是否正整数在业务层校验，数据库只对 status 做 CHECK——把长度规则写进 SQL 反而会挡住以后调整。

## 4 对象与表映射

项目不用 ORM，`Store` 用参数化 SQL，`sqlite3.Row` 直接转成字典：

| 界面/业务对象 | 表.字段 |
| --- | --- |
| 任务的 title / course / due / status / notes | tasks 同名字段 |
| 确认单 payload（dict） | pending.payload（JSON 文本） |
| 确认单有效期 | pending.expires_at |
| 操作记录的 detail（字段快照） | audit.detail（JSON 文本） |
| 模型消息 role/content | messages.role / messages.content |

这种映射是“字典 ↔ 行”的直接对应，没有实体类和映射文件，写清楚是为了让读代码的人不用猜。

## 5 索引与读写流程

`idx_tasks_status_due(status, due)` 服务两个高频查询：待完成列表、逾期统计。列表排序为 `status DESC, due IS NULL, due, id`，把没定日期的排在有日期的后面。

确认流程：

```text
BEGIN IMMEDIATE
  SELECT * FROM pending WHERE token = ?
  拒绝 used = 1
  拒绝 expires_at < now
  按 action 插入或更新 tasks
  UPDATE pending SET used = 1
  INSERT INTO audit(...)
COMMIT
```

任一步失败整体回滚，重复确认不会写第二条任务。生成新确认单时顺手清掉已过期的 pending，保持表小。

## 6 一致性与恢复

建表用 `CREATE TABLE IF NOT EXISTS`，启动不清库。当前没有自动备份：停服务后复制整个库文件即可；运行中要备份应该用 SQLite backup API，只拷主文件会漏 WAL。数据迁移与恢复是后续事项，代码里没有。

## 7 安全与隐私

- 所有输入走参数绑定，字符串里的 SQL 只当数据（有对应测试）。
- 数据库文件在本机账号可读目录，没有加密。
- 接了外部模型时，最近消息和工具结果会发给模型服务，所以不要录密码、身份证这类内容；界面上没有就此弹提示，属于使用约定。
- 本版没有删除任务的接口；日志保留期限与多用户隔离留给下一版。
