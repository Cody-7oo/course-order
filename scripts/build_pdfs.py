"""Generate readable design PDFs from repository sources."""
from pathlib import Path
from xml.sax.saxutils import escape
import re
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether,LongTable
from reportlab.graphics.shapes import Drawing,Rect,String,Line,Polygon,Ellipse

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'/'pdf';OUT.mkdir(parents=True,exist_ok=True)
pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
font='STSong-Light'
styles={
 'body':ParagraphStyle('body',fontName=font,fontSize=10.5,leading=16,spaceAfter=6,wordWrap='CJK'),
 'title':ParagraphStyle('title',fontName=font,fontSize=23,leading=32,spaceAfter=20,textColor=colors.HexColor('#315b46')),
 'h':ParagraphStyle('h',fontName=font,fontSize=14,leading=23,spaceBefore=12,spaceAfter=9,keepWithNext=True),
 'small':ParagraphStyle('small',fontName=font,fontSize=8.5,leading=14,wordWrap='CJK')}

def txt(text):return escape(re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',text).replace('**','').replace('`',''))

def diagram(kind):
    d=Drawing(470,235)
    ink=colors.HexColor('#315b46'); pale=colors.HexColor('#eff3e6')
    def box(x,y,w,h,label,ellipse=False):
        if ellipse:d.add(Ellipse(x+w/2,y+h/2,w/2,h/2,fillColor=pale,strokeColor=ink))
        else:d.add(Rect(x,y,w,h,fillColor=pale,strokeColor=ink,rx=4))
        lines=label.split('\n')
        for i,line in enumerate(lines):d.add(String(x+w/2,y+h/2+(len(lines)-1)*7-i*14-3,line,fontName=font,fontSize=9,textAnchor='middle',fillColor=ink))
    def arrow(x1,y1,x2,y2,label=''):
        d.add(Line(x1,y1,x2,y2,strokeColor=ink,strokeWidth=.8))
        import math
        a=math.atan2(y2-y1,x2-x1); r=5
        pts=[x2,y2,x2-r*math.cos(a-.5),y2-r*math.sin(a-.5),x2-r*math.cos(a+.5),y2-r*math.sin(a+.5)]
        d.add(Polygon(pts,fillColor=ink,strokeColor=ink))
        if label:d.add(String((x1+x2)/2+4,(y1+y2)/2+7,label,fontName=font,fontSize=8,fillColor=ink))
    if kind=='architecture':
        for x,y,t in [(10,165,'浏览器工作台'),(170,165,'HTTP 接入'),(330,165,'Agent / 模型'),(10,50,'MCP 客户端'),(170,50,'Store 业务工具'),(330,50,'SQLite')]:box(x,y,130,40,t)
        arrow(140,185,170,185);arrow(300,185,330,185);arrow(235,165,235,90);arrow(395,165,270,90);arrow(140,70,170,70);arrow(300,70,330,70)
    elif kind=='usecase':
        box(0,95,70,45,'学生')
        for y,t in [(180,'查看与搜索任务'),(125,'对话查询'),(70,'生成修改确认单'),(15,'确认执行与导出')]:
            box(200,y,220,36,t,True);arrow(70,117,200,y+18)
    elif kind=='activity':
        nodes=[(0,175,'输入'),(175,175,'参数校验'),(350,175,'返回只读结果'),(175,100,'生成确认单'),(0,25,'取消：不修改'),(175,25,'用户确认'),(350,25,'事务写入+日志')]
        for x,y,t in nodes:box(x,y,115,35,t)
        arrow(115,192,175,192);arrow(290,192,350,192,'只读');arrow(232,175,232,135,'修改');arrow(232,100,232,60);arrow(175,42,115,42,'取消');arrow(290,42,350,42,'有效')
    elif kind=='class':
        box(0,135,135,85,'Handler\ndo_GET / do_POST\nHost / Origin校验');box(170,135,135,85,'Agent（模块）\nchat / model_call\nfallback');box(170,10,135,95,'Store\npropose / confirm\nlist_tasks / history\nexport_markdown');box(340,10,125,95,'SQLite\ntasks / pending\naudit / messages')
        arrow(135,175,170,175);arrow(65,135,170,70);arrow(238,135,238,105);arrow(305,57,340,57)
    elif kind=='sequence':
        xs=[40,160,285,420];labels=['学生 / 浏览器','HTTP接入','Store','SQLite']
        for x,label in zip(xs,labels):box(x-35,195,70,27,label);d.add(Line(x,10,x,195,strokeColor=ink,strokeDashArray=[3,3]))
        for y,a,b,label in [(173,0,1,'1 提交新增'),(148,1,2,'2 生成确认单'),(123,2,3,'3 保存快照'),(98,1,0,'4 返回确认卡'),(73,0,1,'5 点击确认'),(48,1,2,'6 confirm(token)'),(23,2,3,'7 校验+任务+日志')]:arrow(xs[a],y,xs[b],y,label)
    else:
        for x,y,t in [(0,160,'学生'),(175,160,'浏览器'),(350,160,'HTTP接入'),(350,35,'Agent'),(175,35,'Store'),(0,35,'数据库')]:box(x,y,110,40,t)
        arrow(110,180,175,180,'1 输入');arrow(285,180,350,180,'1.1 请求');arrow(405,160,405,75,'1.2 对话');arrow(350,55,285,55,'1.3 提议');arrow(175,55,110,55,'1.4 存单');arrow(230,160,230,75,'2 确认后执行')
    return d

def build(source,out):
    story=[];lines=source.read_text(encoding='utf-8').splitlines();i=0;fences=0
    while i<len(lines):
        line=lines[i].strip();i+=1
        if not line:continue
        if line.startswith('```'):
            content=[]
            while i<len(lines) and not lines[i].startswith('```'):content.append(lines[i]);i+=1
            i+=1
            if source.stem=='system-design':
                kinds=['architecture','usecase','activity','class','sequence'];kind=kinds[min(fences,len(kinds)-1)];fences+=1
                preceding=[]
                if story and isinstance(story[-1],Paragraph):
                    preceding.insert(0,story.pop())
                    if story and isinstance(story[-1],Paragraph) and story[-1].style.name=='h':
                        preceding.insert(0,story.pop())
                story.append(KeepTogether(preceding+[diagram(kind),Spacer(1,9)]))
            elif source.stem=='database-design':
                # ER field listing remains readable and is paired with a relationship figure.
                story.append(Paragraph('逻辑关系：一项任务可对应多条操作日志；确认单与消息独立存储。',styles['body']))
                data=[['TASK','PENDING','AUDIT','MESSAGE'],['id PK','token PK','id PK','id PK'],['title / course','action / payload','task_id（逻辑关联）','role / content'],['due / status','expires_at / used','action / detail','created_at']]
                table=Table([[Paragraph(txt(v),styles['small']) for v in r] for r in data],colWidths=[117]*4)
                table.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.HexColor('#bac6b5')),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e6eddb')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8)]));story.append(table)
            else:
                for x in content:story.append(Paragraph(txt(x),styles['small']))
            continue
        if line.startswith('|'):
            rows=[line]
            while i<len(lines) and lines[i].strip().startswith('|'):rows.append(lines[i].strip());i+=1
            rows=[r for r in rows if not re.fullmatch(r'[|\s:\-]+',r)]
            values=[[Paragraph(txt(v.strip()),styles['small']) for v in r.strip('|').split('|')] for r in rows]
            cols=max(map(len,values));table=LongTable(values,colWidths=[470/cols]*cols,repeatRows=1,hAlign='LEFT',splitByRow=1)
            if story and isinstance(story[-1],Paragraph):story[-1].keepWithNext=False
            table.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.HexColor('#cbd3c4')),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e6eddb')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]));story.extend([table,Spacer(1,10)]);continue
        if line.startswith('# '):story.append(Paragraph(txt(line[2:]),styles['title']))
        elif line.startswith('## '):
            story.append(Paragraph(txt(line[3:]),styles['h']))
            if line.startswith('## 7 接口') and source.stem=='system-design':story.append(diagram('collaboration'))
        else:story.append(Paragraph(txt(line.lstrip('> ')),styles['body']))
    def footer(c,doc):
        c.setFont(font,8);c.setFillColor(colors.HexColor('#788277'));c.drawString(62,34,'课序 · 卓均浩 3124004227 · 2026-12-07');c.drawRightString(535,34,str(doc.page))
    doc=SimpleDocTemplate(str(out),pagesize=(595.28,841.89),rightMargin=62,leftMargin=62,topMargin=55,bottomMargin=55,title=source.stem,author='卓均浩（）')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)

for stem,name in [('requirements','课序_软件需求说明书'),('system-design','课序_系统设计说明书'),('database-design','课序_数据库设计说明书')]:
    output=OUT/(name+'.pdf');build(ROOT/'docs'/(stem+'.md'),output);print(output)
