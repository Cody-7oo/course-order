"""Build the defence deck for 课序 (python-pptx)."""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

BASE = Path(__file__).resolve().parent.parent
FIG = BASE / "docs" / "figures"

INK = RGBColor(0x24, 0x37, 0x2F)
GREEN = RGBColor(0x31, 0x5B, 0x46)
LIME = RGBColor(0xD7, 0xEB, 0x9A)
PAPER = RGBColor(0xF4, 0xF3, 0xEC)
WHITE = RGBColor(0xFF, 0xFE, 0xFA)
MUTED = RGBColor(0x78, 0x82, 0x77)
RED = RGBColor(0xA3, 0x47, 0x31)

SONG = "SimSun"
YAHEI = "Microsoft YaHei"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def txbox(slide, l, t, w, h, text, size=18, font=YAHEI, color=INK,
          bold=False, align=PP_ALIGN.LEFT, spacing=1.35, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.name = font
        r.font.bold = bold
        r.font.color.rgb = color
    return box


def rect(slide, l, t, w, h, fill, line=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.75)
    shp.shadow.inherit = False
    return shp


def page(title, kicker="课序 · 校园作业管家"):
    s = prs.slides.add_slide(BLANK)
    rect(s, 0, 0, 13.333, 7.5, PAPER)
    rect(s, 0, 0, 0.22, 7.5, GREEN)
    txbox(s, 0.85, 0.52, 9, 0.4, kicker.upper(), size=11, font=YAHEI, color=MUTED)
    txbox(s, 0.85, 0.82, 11.4, 0.9, title, size=32, font=SONG, color=INK)
    rect(s, 0.87, 1.72, 1.6, 0.03, GREEN)
    return s


def bullets(slide, l, t, w, items, size=15, gap=1.5, color=INK):
    y = t
    for head, body in items:
        txbox(slide, l, y, w, 0.34, head, size=size + 1, font=YAHEI, bold=True, color=color)
        txbox(slide, l, y + 0.36, w, 0.7, body, size=size - 1, font=YAHEI, color=MUTED)
        y += gap * (0.62 if not body else 1.02)


def table(slide, l, t, w, rows, col_w=None, size=12):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(l), Inches(t),
                                   Inches(w), Inches(0.42 * len(rows)))
    tbl = shape.table
    if col_w:
        for i, cw in enumerate(col_w):
            tbl.columns[i].width = Inches(cw)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(val)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if r else RGBColor(0xEC, 0xEE, 0xE3)
            cell.margin_left = Inches(0.09)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            for p in cell.text_frame.paragraphs:
                p.line_spacing = 1.1
                for run in p.runs:
                    run.font.size = Pt(size)
                    run.font.name = YAHEI
                    run.font.color.rgb = INK if r else MUTED
                    run.font.bold = r == 0
    return tbl


# ---------------- 1 cover ----------------
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, 13.333, 7.5, GREEN)
txbox(s, 0.95, 1.15, 2, 0.4, "COURSE / ORDER", size=12, font=YAHEI, color=RGBColor(0xA9, 0xC0, 0xA3))
txbox(s, 0.9, 1.55, 6, 1.6, "课序", size=76, font=SONG, color=WHITE)
txbox(s, 1.0, 3.15, 7.6, 0.9, "校园作业管家 · 答辩", size=25, font=SONG, color=LIME)
txbox(s, 1.0, 3.95, 7.4, 1.6,
      "一个先核对、再落库的作业清单工具\n自然语言说一句，助手提出改动，人来确认",
      size=14, font=YAHEI, color=RGBColor(0xD6, 0xE4, 0xCD))
txbox(s, 1.0, 5.85, 8, 0.9,
      "软件工程 · 计科24级78班\n卓均浩 3124004227　2026-12-06",
      size=13, font=YAHEI, color=RGBColor(0xA9, 0xC0, 0xA3))
rect(s, 9.4, 1.3, 3.1, 4.9, RGBColor(0x27, 0x4B, 0x39))
txbox(s, 9.6, 1.5, 2.7, 0.5, "PROJECT FACTS", size=10, font=YAHEI, color=RGBColor(0x8F, 0xAE, 0x85))
txbox(s, 9.6, 2.0, 2.8, 3.9,
      "Python 3.11\n标准库 HTTP + SQLite\n四张表 / 25 项单测\ntool call 白名单\nMCP stdio 接入\n单机单用户",
      size=14, font=YAHEI, color=RGBColor(0xE2, 0xEC, 0xD8), spacing=1.9)

# ---------------- 2 problem ----------------
s = page("记下来之后，问题才刚开始", "01 问题")
bullets(s, 0.9, 2.0, 5.3, [
    ("通知是散的", "课程群、课程平台、学委转发的截图，三处地方三套说法，同一份作业有两个截止时间。"),
    ("清单是死的", "Notes 和备忘录能记，但改期要翻回去找那一条，改完就忘了原定哪天。"),
    ("助手是虚的", "让模型直接改数据库，它容易听岔日期；出了错，连哪一步改的都查不到。"),
], size=16)
rect(s, 6.7, 1.95, 5.7, 4.6, WHITE, line=RGBColor(0xDC, 0xDF, 0xD3))
txbox(s, 7.0, 2.15, 5.1, 0.5, "口头调研：问了室友和同班 4 位同学", size=13, font=YAHEI, bold=True)
txbox(s, 7.0, 2.62, 5.1, 3.7,
      "· “我会把作业记在备忘录，但从不回头看。”\n\n"
      "· “老师改截止时间只在群里说一句，我经常按旧的做。”\n\n"
      "· “不是不知道有作业，是不知道还有哪些没交。”\n\n"
      "共性问题：缺的不是提醒，而是能查、能改、改得有据可查的一份清单。",
      size=13, font=YAHEI, color=RGBColor(0x4A, 0x57, 0x45), spacing=1.2)

# ---------------- 3 one-liner ----------------
s = page("把作业收进一张清单，再让助手动手", "02 产品")
rect(s, 0.9, 2.0, 11.5, 1.15, GREEN)
txbox(s, 1.25, 2.25, 10.8, 0.8, "说一句 → 助手提出改动 → 人核对确认 → 落库并留痕", size=24, font=SONG, color=WHITE)
for i, (h, b) in enumerate([
    ("说", "自然语言一句：“数据库实验四改到 11 月 26 号”"),
    ("做", "模型只挑白名单工具，参数由后端逐字段校验"),
    ("核", "生成 10 分钟有效的一次性确认单，字段摊开给人看"),
    ("记", "同事务写任务与审计日志，改了什么 30 秒后还能查"),
]):
    x = 0.9 + i * 2.95
    rect(s, x, 3.55, 2.7, 1.9, WHITE, line=RGBColor(0xDC, 0xDF, 0xD3))
    txbox(s, x + 0.25, 3.72, 2.2, 0.6, h, size=30, font=SONG, color=GREEN)
    txbox(s, x + 0.25, 4.35, 2.25, 1.0, b, size=11, font=YAHEI, color=MUTED)
txbox(s, 0.9, 5.75, 11.4, 1.2,
      "范围先收窄：不做多平台自动抓取，不做自动提交，不做多用户。单机、单用户、能跑通一条完整链路先。",
      size=14, font=YAHEI, color=RGBColor(0x4A, 0x57, 0x45))

# ---------------- 4 feature map ----------------
s = page("功能拆成三块，边界写在前头", "03 范围")
rows = [
    ["模块", "已实现", "边界"],
    ["前台工作台", "列表、状态筛选、标题搜索、统计四格、Markdown 导出", "只有桌面宽屏，未做移动端"],
    ["改动入口", "新增 / 完成 / 改期，统一走确认单；取消不产生写入", "不支持改标题，需要重新录一条"],
    ["助手", "tool call 白名单 list_tasks、propose_change；失败退回规则模式", "没有多轮跨会话记忆"],
    ["后台", "操作记录（最近 100 条）、概览、导出预览", "没有用户管理，因为没有多用户"],
    ["接入", "本机 HTTP 8767 / DeepSeek 脚本 8768 / MCP stdio", "未做公网部署与鉴权"],
]
table(s, 0.9, 2.0, 11.5, rows, col_w=[1.7, 6.0, 3.8], size=12)

# ---------------- 5 confirm flow ----------------
s = page("关键设计：先核对，再落库", "04 设计")
bullets(s, 0.9, 2.05, 6.0, [
    ("为什么不让模型直接写", "日期是最容易听岔的字段。写错一条截止日期，比多问一次麻烦得多。"),
    ("确认单怎么存", "pending 表存 token、action、payload、过期时间；十分钟过期，一次性使用。"),
    ("事务怎么切", "confirm 里 BEGIN IMMEDIATE，校验未用未过期 → 写任务 → 标记已用 → 写审计，任一步失败整体回滚。"),
], size=15, gap=1.55)
rect(s, 7.1, 2.0, 5.3, 4.5, RGBColor(0x20, 0x24, 0x1F))
txbox(s, 7.35, 2.15, 4.9, 4.2,
      "# core.py\nWITH pending AS (\n  token, action, payload,\n  created_at, expires_at, used\n)\n\nBEGIN IMMEDIATE\n  SELECT ... FOR pending\n  check used = 0\n  check expires_at > now\n  INSERT / UPDATE tasks\n  UPDATE pending SET used = 1\n  INSERT INTO audit(...)\nCOMMIT",
      size=11, font="Consolas", color=RGBColor(0xDB, 0xE6, 0xD3), spacing=1.25)
txbox(s, 0.9, 6.55, 11.4, 0.6,
      "测试覆盖：确认前任务数不变、重复确认被拒、过期确认被拒、任务不存在时整体回滚。",
      size=13, font=YAHEI, color=MUTED)

# ---------------- 6 architecture ----------------
s = page("四层结构，一份业务规则", "05 架构")
layers = [
    ("界面", "static/index.html · app.js · style.css", "textContent 建节点，模型输出不按 HTML 执行"),
    ("接入", "app.py：HTTP 路由、Host/Origin/会话令牌校验", "只监听 127.0.0.1"),
    ("业务", "core.py：Store 校验、确认单、事务；agent.py：模型与工具分派", "Web 与 MCP 共用同一套 Store"),
    ("存储", "SQLite：tasks / pending / audit / messages", "WAL 模式，连接在上下文退出时关闭"),
]
for i, (name, tech, note) in enumerate(layers):
    y = 2.0 + i * 1.08
    rect(s, 0.9, y, 1.5, 0.9, GREEN)
    txbox(s, 0.9, y + 0.24, 1.5, 0.5, name, size=17, font=SONG, color=WHITE, align=PP_ALIGN.CENTER)
    rect(s, 2.45, y, 6.4, 0.9, WHITE, line=RGBColor(0xDC, 0xDF, 0xD3))
    txbox(s, 2.65, y + 0.1, 6.0, 0.35, tech, size=13, font=YAHEI, bold=True)
    txbox(s, 2.65, y + 0.45, 6.0, 0.35, note, size=11, font=YAHEI, color=MUTED)
rect(s, 9.15, 2.0, 3.3, 4.2, RGBColor(0x27, 0x4B, 0x39))
txbox(s, 9.35, 2.15, 3.0, 0.4, "为什么不用框架", size=12, font=YAHEI, color=LIME)
txbox(s, 9.35, 2.55, 2.95, 3.5,
      "课设规模只有四张表和六个接口。\n\n标准库够用，少一层依赖，打包和讲清都省事。\n\n代价：路由、静态文件、错误处理都要自己写。",
      size=12, font=YAHEI, color=RGBColor(0xD6, 0xE4, 0xCD), spacing=1.3)

# ---------------- 7 database ----------------
s = page("四张表，够用不加戏", "06 数据")
rows = [
    ["表", "字段要点", "作用"],
    ["tasks", "id, title, course, due, status(todo/done), notes, created_at, updated_at", "作业本体；status 有 CHECK 约束，due 建联合索引"],
    ["pending", "token(PK), action, payload, created_at, expires_at, used", "确认单；过期即清理，used 保证一次性"],
    ["audit", "id, action, task_id, detail, created_at", "只追加；detail 存当时的参数快照"],
    ["messages", "id, role, content, created_at", "对话历史；取最近 12 条给模型"],
]
table(s, 0.9, 2.0, 11.5, rows, col_w=[1.5, 6.2, 3.8], size=11)
txbox(s, 0.9, 5.55, 11.4, 1.4,
      "索引 idx_tasks_status_due(status, due) 服务两个高频查询：待完成列表、逾期统计。\n"
      "没有做外键级联也没有做软删除：单用户工具里，删错一条的代价远小于误删一片的风险，所以干脆不提供物理删除。",
      size=13, font=YAHEI, color=RGBColor(0x4A, 0x57, 0x45), spacing=1.35)

# ---------------- 8 agent ----------------
s = page("模型只能挑工具，不能直接动数据", "07 智能体")
bullets(s, 0.9, 2.0, 5.6, [
    ("工具白名单", "list_tasks（只读）与 propose_change（只生成确认单），没有删除、没有批量写。"),
    ("失败要说清", "401 认证、402 余额、404 接口、429 限流分别提示，保存成功不等于连得上。"),
    ("兜底可用", "没有密钥时明确显示规则演示模式，表单照用，不把规则解析包装成模型理解。"),
], size=15, gap=1.55)
if (FIG / "chat.png").exists():
    s.shapes.add_picture(str(FIG / "chat.png"), Inches(6.9), Inches(1.95), width=Inches(5.6))
txbox(s, 6.9, 6.35, 5.6, 0.6, "真实 DeepSeek 调用记录见 docs/live-model-test.json", size=11,
      font=YAHEI, color=MUTED)

# ---------------- 9 prototype ----------------
s = page("原型走查：一屏一动作", "08 原型")
if (FIG / "proto-workbench.png").exists():
    s.shapes.add_picture(str(FIG / "proto-workbench.png"), Inches(0.9), Inches(1.95), width=Inches(7.3))
if (FIG / "proto-confirm.png").exists():
    s.shapes.add_picture(str(FIG / "proto-confirm.png"), Inches(8.45), Inches(1.95), width=Inches(4.0))
txbox(s, 0.9, 6.35, 11.4, 0.9,
      "7 个界面：工作台 / 新增 / 确认单 / 助手对话 / 详情 / 操作记录 / 概览与导出。每屏只留一个主要动作，"
      "确认单是唯一写入口。",
      size=13, font=YAHEI, color=RGBColor(0x4A, 0x57, 0x45))

# ---------------- 10 sprint ----------------
s = page("冲刺 14 天：中途返工两次", "09 冲刺")
if (FIG / "burndown.png").exists():
    s.shapes.add_picture(str(FIG / "burndown.png"), Inches(0.75), Inches(1.85), width=Inches(8.2))
rows = [
    ["阶段", "完成", "被砍"],
    ["D1-D4", "业务工具、确认单、25 项单测", "—"],
    ["D5-D8", "工作台、导出、原型返工", "移动端适配"],
    ["D9-D12", "DeepSeek 工具闭环、MCP 接入", "提醒推送"],
    ["D13-D14", "文档、PPT、vlog", "公网部署评估"],
]
table(s, 9.2, 1.95, 3.4, rows, col_w=[1.0, 1.5, 0.9], size=10)
txbox(s, 9.2, 4.6, 3.3, 1.9,
      "两次明显落后：\n· D5 原型确认单弹层重画\n· D9 模型联调卡权限与余额\n都靠砍功能补回来，不是加班补回来。",
      size=11, font=YAHEI, color=MUTED, spacing=1.3)

# ---------------- 11 test ----------------
s = page("验证：能跑的才算做过", "10 测试")
rows = [
    ["检查", "方式", "结果"],
    ["单元测试", "python -m unittest discover -s tests -v", "25 项全部通过"],
    ["HTTP 检查", "scripts/check_http.py 起子进程打真实接口", "GET/POST 与非法 Host 均符合预期"],
    ["MCP 检查", "官方 MCP SDK stdio 客户端", "工具列表、只读调用、确认后写入通过"],
    ["真实模型", "DeepSeek chat completions + tool call", "查询与确认闭环通过，脱敏记录留档"],
    ["清理与持久化", "临时库删除、重启后数据仍在", "修复连接未关闭导致的删除失败"],
]
table(s, 0.9, 2.0, 11.5, rows, col_w=[1.8, 6.0, 3.7], size=11)
txbox(s, 0.9, 5.5, 11.4, 1.2,
      "踩过的坑：SQLite 连接出了 with 语句没关，Windows 上临时库删不掉；改成 try/finally 里 close，"
      "事务用独立的上下文。测试能不能清理自己留下的文件，也是程序行为的一部分。",
      size=13, font=YAHEI, color=RGBColor(0x4A, 0x57, 0x45), spacing=1.3)

# ---------------- 12 gaps ----------------
s = page("没做完的部分，比做完的更重要", "11 不足")
items = [
    ("没有多用户", "现在只有本机单用户，没有登录、没有数据隔离；多人要用得先补身份和权限。"),
    ("没有提醒", "只做清单不做推送。计划里的“分钟级提醒”在 D10 被砍，因为提醒要靠常驻进程。"),
    ("没有上线", "只监听 127.0.0.1。要给别人用，需要 HTTPS、鉴权、持久存储和部署方案。"),
    ("原型不是专业工具", "这版是手写 HTML 的可点击原型，交互能走查，但不能替代墨刀/Axure 的交付格式。"),
]
for i, (h, b) in enumerate(items):
    y = 2.0 + i * 1.15
    txbox(s, 0.9, y, 3.1, 0.5, h, size=16, font=YAHEI, bold=True)
    txbox(s, 0.9, y + 0.42, 11.2, 0.6, b, size=13, font=YAHEI, color=MUTED)
txbox(s, 0.9, 6.5, 11.4, 0.6, "下一步按顺序：先补测试覆盖不到的边界 → 再补鉴权与部署 → 最后才是提醒。",
      size=13, font=YAHEI, color=GREEN)

# ---------------- 13 takeaway ----------------
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, 13.333, 7.5, GREEN)
txbox(s, 0.95, 1.1, 8, 0.4, "12 体会", size=11, font=YAHEI, color=RGBColor(0x8F, 0xAE, 0x85))
txbox(s, 0.9, 1.5, 10.5, 3.6,
      "一人分饰四角，最先崩的不是代码，是判断。\n"
      "写需求时觉得什么都要，写测试时才知道边界在哪。\n\n"
      "让模型“聪明”不是重点，让它在错的时候不造成损失才是。",
      size=26, font=SONG, color=WHITE, spacing=1.6)
txbox(s, 0.95, 5.6, 11, 1.0,
      "仓库 github.com/Cody-7oo/course-order　·　演示 127.0.0.1:8767　·　谢谢老师与助教",
      size=13, font=YAHEI, color=RGBColor(0xC8, 0xD8, 0xBD))

out = BASE / "output" / "课序_答辩PPT.pptx"
out.parent.mkdir(parents=True, exist_ok=True)
prs.save(out)
print("saved", out)
