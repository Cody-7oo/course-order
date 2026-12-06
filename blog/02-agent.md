# 课序：我给自己写了个作业管家，还先给它配了把锁

| 这个作业属于哪个课程 | [计科24级78班](https://edu.cnblogs.com/campus/gdgy/Class78-Grade2024-CS) |
| --- | --- |
| 这个作业要求在哪里 | [构建一个能说会做的智能体](https://edu.cnblogs.com/campus/gdgy/Class78-Grade2024-CS/homework/16761) |
| 这个作业的目标 | 把自然语言变成能核对、能追责的工具调用，顺便想清楚“让模型动手”该放到哪一步 |
| 学号 | 3124004227 卓均浩 |

## 我想让它干的那一件事

作业的麻烦不全是记不住，更多是记下来之后不知道该看哪一张。三门课的实验报告、课堂展示、平时作业混在一起，在备忘录里排成一条时间线，翻到某一条的时候已经想不起来它属于哪门课、当时老师有没有说过可以晚交。所以我把范围压得很小：一张能查、能改期、能打勾的清单，外加一个能用中文指挥这张清单的助手。项目叫“课序”。

需求最后落成八条，写在 `docs/requirements.md` 里，从 F01 任务录入排到 F08 导出 Markdown。真正写代码的时候我只盯着其中三条：确认之前不能写入、确认单只能用一次、模型挂了之后人还能用表单干活。这三条不是功能列表里最花哨的，但少了任何一条，这个项目就变成“我说了话它随便改我的表”。

## 一句话进来之后

业务流是这样的：输入一句话 → 助手决定调读取工具还是提议工具 → 服务端把字段重新校一遍 → 要么直接回列表，要么给一张确认单 → 我点确认 → 事务里写任务、标记确认单已用、记一条审计 → 刷新界面。

读和写在这里被拆成两条完全不同的路。读取工具读多少遍都不改变任何东西，随便调；写只有一条出口，而且它叫“提议”，不叫“新增”——`propose_change` 做的事是校验参数、把清洗过的字段塞进 `pending` 表、返回一个 token。真正落库在 `confirm` 里。

为什么要绕这一下，我想了两天。最开始我是想省事的：模型说“新增作业，截止 12-10”，直接在对话函数里 `INSERT` 完事。问题出在一次真实测试，模型把“下周三”算成了 12-09，而那天是周二。如果当时是直接写入，我会在一个错误的日子上提醒自己交作业，而且不会有任何痕迹。多一次确认，代价是点一下鼠标；少一次确认，代价是我得回头翻表格才发现写错了。这个交换很便宜，我算完就决定加确认单。

确认单本身也有讲究。它在 `pending` 表里躺着，10 分钟过期，`used` 从 0 翻到 1 之后就不能再用。确认的时候前端只发 token 一个字段，不发标题和日期——因为如果确认时让前端重新提交一遍，我看到的和真正写进去的可能是两份东西，那确认就白做了。

## 实现里几个具体的点

后端是 Python 标准库的 `http.server` 加 `sqlite3`，没有框架，也没有 ORM。前端三个静态文件 `static/index.html`、`app.js`、`style.css`，服务默认只监听 `127.0.0.1:8767`，库在 `data/tasks.sqlite3`，可以通过环境变量 `COURSE_DB` 换位置。

四张表。任务表是这样写的：

```sql
CREATE TABLE IF NOT EXISTS tasks (
  id INTEGER PRIMARY KEY, title TEXT NOT NULL,
  course TEXT NOT NULL DEFAULT '', due TEXT,
  status TEXT NOT NULL DEFAULT 'todo' CHECK(status IN ('todo','done')),
  notes TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_tasks_status_due ON tasks(status, due);
```

另外三张是 `pending`、`audit`、`messages`。`audit` 那张我一开始觉得多余，后来发现它是唯一能回答“上周到底改了什么”的表，`task_id` 还保留已完成任务的编号，所以它记的是历史，不是快照。

接口一共七个，写操作都校验 `Host`、`Origin` 和会话令牌。拿最短的那个举例：`POST /api/confirm`，请求体只有 `{"token": "..."}` 一个键，服务端 `BEGIN IMMEDIATE` 拿写锁，查这张单子有没有被用过、有没有过期，然后写任务、`UPDATE pending SET used=1`、插一条 `audit`，四步在同一个事务里，任何一步抛错整个回滚。

工具白名单只有两个：`list_tasks` 和 `propose_change`。`propose_change` 的 description 里我写了一句“生成任务修改确认单，不执行修改；不得假设修改已经成功”。这句不是给老师看的，是给模型看的——工具描述里不写死这一条，它很容易在回复里说成“已经帮你加好了”，而我还在等确认单。

`mcp_server.py` 那边用官方 Python SDK 起 stdio 服务，工具是 `list_tasks`、`propose_add_task`、`propose_complete_task`、`propose_reschedule`、`confirm_change`、`export_tasks`，比 Web 白名单多几个，因为 MCP 客户端自己知道要干什么，不需要模型猜动作。底层都是同一个 `core.Store`，规则不用写两遍。

## 一个删不掉的临时文件

`tests/test_core.py` 每个用例起一个 `tempfile.TemporaryDirectory()`，用完 `cleanup()`。有段时间在 Windows 上会报 `PermissionError`，说目录非空、删不掉，单独跑某一条又没事。查了半天才明白：`with sqlite3.connect(...) as c` 只管事务提交或回滚，不管关闭连接，文件句柄还在进程里开着，Windows 不放行删除。

修法是在 `core.py` 里包一层上下文管理器：

```python
@contextmanager
def connect(self):
    c = sqlite3.connect(self.path, timeout=10)
    c.row_factory = sqlite3.Row
    try:
        with c:
            yield c
    finally:
        c.close()
```

所有方法都走这一个出口，包括测试里的临时库。改完 25 条测试照样全过，但 `tearDown` 不再报错。这件事改了我的一个判断：以前“测试通过”在我这儿等于断言全绿，现在我还会看进程退出时有没有留下东西。删不掉的临时文件、没关掉的连接也是缺陷，只是它不吭声。

## 怎么跑起来看

```powershell
python app.py
```

打开 http://127.0.0.1:8767 。想接真实模型就 `python scripts/run_deepseek.py`，在终端粘贴密钥（不回显、不落盘），再开 8768 那个端口。界面截图在仓库 `shots/01-workbench.png`，左边是清单，右边是对话，清单上方四个数字分别是待完成、今天截止、逾期、已完成（见图）。

![课序工作台](https://img2024.cnblogs.com/blog/3850584/202612/3850584-20261207044012399-1403792475.png)

可以照这几句试：

```text
查看作业
新增作业：数据库实验报告；截止：2026-12-12；课程：数据库
完成任务 1
```

第一句直接列出来；第二句只生成确认单，这会儿清单还是空的，点“确认保存”才多一行；第三句同样要确认，确认完统计里的“已完成”才变。故意把日期写成 `2026-02-30` 会被挡回去，提示日期须为有效的 YYYY-MM-DD——校验在 `Store.propose` 里，不在模型那里，模型算错日期也过不来。没有配置密钥的时候界面明写“规则演示模式”，只认上面这三种固定句式，它验证的是流程，不是理解力。

验证命令两条：

```powershell
python -m unittest discover -s tests -v
python scripts/check_http.py
```

25 项单元测试、HTTP 子进程检查和 MCP stdio 检查都过了，输出留在 `docs/test-results.txt`。12 月 7 日接上真实 DeepSeek，把查询、生成新增确认单、确认写入、标记完成整条链走了一遍，确认前任务数不变、确认后多一条，脱敏记录在 `docs/live-model-test.json`。

## 分工和心得

小组就我一个人，所以四个角色是我自己排的：需求写 `docs/requirements.md` 和验收条件，后端写 `core.py` 的校验与事务，前端是那三个静态文件，测试按功能点补 `tests/test_core.py`。一人分饰四角最直接的代价是切换成本——需求写到一半想到“这个字段库里没有”，就得停下改表，改完表前端要动，动完前端测试断言跟着变。四个角色的边界在一个人身上其实是虚的，唯一的补偿是我不用跟任何人解释“为什么这么设计”，因为做决定的本来就是同一个脑子。

三条真实的体会：

模型在工具调用里最容易错的是日期。不是格式，是语义——“下周三”“这周五之前”“还有十天”这三种说法它能给出三个结果。我的应对不是教它算，是让 `propose` 严格只收 `YYYY-MM-DD`，说不清就在提示词里要求它反问。宁可多问一轮。

让模型直接写代码执行，不如给它限定白名单的工具。这条我是先试错才认的：一开始想过让它生成 SQL 再跑，试了两个用例就放弃——一是注入的边界全得我自己兜，二是出错时根本定位不到哪一步坏。换成两个固定工具、参数由 `propose` 再校一遍之后，出问题的位置永远是那几个。

最后一条和我预想的不一样。我原以为最难的是让模型正确调用工具，实际花时间最多的是确认单的生命周期：过期、重放、确认之前不许写入、任务已经删了还来确认，这四种情况我各写了一条测试（`test_expired_token`、`test_token_cannot_replay`、`test_proposal_does_not_write_task`、`test_missing_task_rejected`）。做智能体最容易高估的是模型，最容易低估的是状态。

## 顺手记下的资料

- [MCP 官方 Python SDK](https://github.com/modelcontextprotocol/python-sdk)，`mcp_server.py` 用的是它 1.27.2 版的 `FastMCP` 和 stdio 传输。
- [DeepSeek API 文档](https://api-docs.deepseek.com/)，工具调用的请求体和错误码对照都在里面，401、402、429 的提示文案是照它写的。
- Python 标准库 `sqlite3` 文档里 Transaction control 那一节，`with connect()` 到底管什么，写得比我任何一次试错都清楚。
- 《构建之法》讲需求的那几章，F01 到 F08 的验收条件格式基本是套着它写的。

仓库：https://github.com/Cody-7oo/course-order
