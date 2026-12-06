# 课序数据库设计说明书

版本：0.1.0；日期：2026-12-07；卓均浩 3124004227。

## 1 范围与环境

使用Python标准库sqlite3，单用户本地SQLite文件。采用WAL日志模式，连接超时10秒。每次业务操作通过上下文管理器创建、提交或回滚并关闭连接。数据库文件与密钥均不提交GitHub。

## 2 概念模型

Task表示任务；Pending表示待确认的命令；Audit表示已成功执行的操作；Message表示会话中的普通用户或助手文本。Pending.payload是校验后的JSON快照，确认时不接收前端重传字段。审计task_id保留历史编号，不设置级联删除。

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

Task与Audit为业务上的一对多逻辑关系，不声称数据库已启用外键约束。Pending可能指向待新增的任务，因此没有task外键。Message独立，不把模型的临时工具调用序列当作普通会话存储。

## 3 关系数据模型与字段

| 表 | 主键 | 字段及约束 | 主要用途 |
| --- | --- | --- | --- |
| tasks | id INTEGER | title非空；course默认空；due可空；status限定todo/done；notes默认空；两个时间戳非空 | 当前任务事实 |
| pending | token TEXT | action、payload、created_at、expires_at非空；used默认0 | 十分钟待确认操作 |
| audit | id INTEGER | action、detail、created_at非空；task_id可空 | 修改事实追踪 |
| messages | id INTEGER | role、content、created_at非空 | 最近对话上下文 |

due保存YYYY-MM-DD，允许直接字典序比较；时间戳保存带+08:00偏移的ISO格式。标题长度、日期有效性及正整数编号在业务层校验，不能描述为SQL中已有的CHECK。任务状态另由SQL CHECK防护。

## 4 对象与关系映射

本项目不使用ORM。Store采用参数化SQL访问，sqlite3.Row映射为Python字典：tasks.title对应界面task.title；pending.payload反序列化为确认单payload；audit.detail保留执行时字段JSON；messages.role/content映射为模型消息对象。说明这种映射可以解释数据流，但不把字典称为ORM实体类。

## 5 索引与读写

tasks(status,due)复合索引用于状态/日期查询。列表默认按状态、是否有日期、日期和编号排序；状态筛选参数使用绑定变量。确认操作先BEGIN IMMEDIATE获取写锁，验证token未使用且未超时，再新增或修改任务、标记used并写audit。任何一步失败全部回滚。重复确认不得再次写入任务。

## 6 一致性和恢复

初始化执行CREATE TABLE IF NOT EXISTS，不清空已有数据。旧确认单在生成新确认单时清理过期项，已使用记录未立即删除。当前无自动备份；可停止服务后复制完整数据库文件备份。运行中备份应使用SQLite backup API，不能只复制主文件而忽略WAL。数据恢复和数据库迁移是后续事项，不宣称已实现。

## 7 安全与隐私

所有用户输入使用SQL参数绑定。数据库保存在本机账号可访问目录，没有数据库加密。若配置外部模型，近期消息及所调用工具结果可能发送到该模型服务，因此不应录入密码、身份证等敏感信息。清单导出包含任务文本，由用户自己保存。本版本没有任务删除接口；日志清理、保留期限和多用户隔离需下一版本设计。
