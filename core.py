"""Single-user task tools. Writes always use a stored, expiring confirmation."""
from __future__ import annotations
import json
import os
import secrets
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from contextlib import contextmanager

TZ = ZoneInfo('Asia/Shanghai')
BASE = Path(__file__).resolve().parent

def now():
    return datetime.now(TZ)

class Store:
    def __init__(self, path=None):
        self.path = str(path or os.environ.get('COURSE_DB', BASE/'data'/'tasks.sqlite3'))
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as c:
            c.executescript('''
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS tasks (
              id INTEGER PRIMARY KEY, title TEXT NOT NULL, course TEXT NOT NULL DEFAULT '',
              due TEXT, status TEXT NOT NULL DEFAULT 'todo' CHECK(status IN ('todo','done')),
              notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_tasks_status_due ON tasks(status,due);
            CREATE TABLE IF NOT EXISTS pending (
              token TEXT PRIMARY KEY, action TEXT NOT NULL, payload TEXT NOT NULL,
              created_at TEXT NOT NULL, expires_at TEXT NOT NULL, used INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS audit (
              id INTEGER PRIMARY KEY, action TEXT NOT NULL, task_id INTEGER,
              detail TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS messages (
              id INTEGER PRIMARY KEY, role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL);
            ''')

    @contextmanager
    def connect(self):
        c = sqlite3.connect(self.path, timeout=10)
        c.row_factory = sqlite3.Row
        try:
            with c:
                yield c
        finally:
            c.close()

    def list_tasks(self, status='all'):
        if status not in ('all','todo','done'):
            raise ValueError('状态只能是 all、todo 或 done')
        with self.connect() as c:
            rows = c.execute('SELECT * FROM tasks WHERE (? = \'all\' OR status=?) '
                             'ORDER BY status DESC, due IS NULL, due, id', (status,status)).fetchall()
        return [dict(r) for r in rows]

    def overview(self):
        tasks = self.list_tasks()
        today = now().date()
        active = [t for t in tasks if t['status']=='todo']
        return dict(total=len(tasks), todo=len(active), done=len(tasks)-len(active),
                    overdue=sum(bool(t['due'] and t['due'] < today.isoformat()) for t in active),
                    today=sum(t['due']==today.isoformat() for t in active), date=today.isoformat())

    def propose(self, action, payload):
        if action not in ('add','complete','reschedule'):
            raise ValueError('不支持此操作')
        if not isinstance(payload,dict):
            raise ValueError('参数必须是对象')
        clean = {}
        if action=='add':
            title = payload.get('title','')
            if not isinstance(title,str) or not title.strip() or len(title)>200:
                raise ValueError('任务标题应为1至200字')
            clean['title']=title.strip()
            for k,limit in [('course',100),('notes',3000)]:
                v=payload.get(k,'')
                if not isinstance(v,str) or len(v)>limit:
                    raise ValueError(f'{k}字段过长或格式错误')
                clean[k]=v.strip()
        else:
            task_id = payload.get('task_id')
            if type(task_id) is not int or task_id<1:
                raise ValueError('任务编号必须是正整数')
            with self.connect() as c:
                row=c.execute('SELECT * FROM tasks WHERE id=?',(task_id,)).fetchone()
            if row is None:
                raise ValueError('任务不存在')
            clean['task_id']=task_id
        if action in ('add','reschedule'):
            due=payload.get('due')
            if due in ('',None):
                due=None
            else:
                if not isinstance(due,str):
                    raise ValueError('日期须为 YYYY-MM-DD')
                try:
                    parsed=datetime.strptime(due,'%Y-%m-%d').date()
                    if parsed.isoformat()!=due: raise ValueError()
                except ValueError:
                    raise ValueError('日期须为有效的 YYYY-MM-DD') from None
            clean['due']=due
        token=secrets.token_urlsafe(24)
        ts=now()
        with self.connect() as c:
            c.execute('DELETE FROM pending WHERE expires_at < ?', (ts.isoformat(),))
            c.execute('INSERT INTO pending VALUES (?,?,?,?,?,0)',
                      (token,action,json.dumps(clean,ensure_ascii=False),ts.isoformat(),(ts+timedelta(minutes=10)).isoformat()))
        label={'add':'新增任务','complete':'完成任务','reschedule':'调整截止日期'}[action]
        return dict(token=token, action=action, label=label, payload=clean,
                    expires_at=(ts+timedelta(minutes=10)).isoformat())

    def confirm(self, token):
        if not isinstance(token,str) or len(token)>100: raise ValueError('无效确认单')
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT * FROM pending WHERE token=?',(token,)).fetchone()
            if row is None or row['used'] or row['expires_at']<now().isoformat():
                raise ValueError('确认单不存在、已使用或已过期，请重新发起')
            p=json.loads(row['payload']); action=row['action']; ts=now().isoformat()
            if action=='add':
                cur=c.execute('INSERT INTO tasks(title,course,due,notes,created_at,updated_at) VALUES (?,?,?,?,?,?)',
                              (p['title'],p['course'],p['due'],p['notes'],ts,ts))
                task_id=cur.lastrowid
            else:
                task_id=p['task_id']
                if action=='complete':
                    cur=c.execute("UPDATE tasks SET status='done',updated_at=? WHERE id=?",(ts,task_id))
                else:
                    cur=c.execute('UPDATE tasks SET due=?,updated_at=? WHERE id=?',(p['due'],ts,task_id))
                if cur.rowcount!=1: raise ValueError('任务已不存在')
            c.execute('UPDATE pending SET used=1 WHERE token=?',(token,))
            c.execute('INSERT INTO audit(action,task_id,detail,created_at) VALUES (?,?,?,?)',
                      (action,task_id,json.dumps(p,ensure_ascii=False),ts))
        return dict(ok=True,task_id=task_id,action=action)

    def save_message(self,role,content):
        with self.connect() as c:
            c.execute('INSERT INTO messages(role,content,created_at) VALUES (?,?,?)',(role,content,now().isoformat()))

    def history(self,limit=12):
        with self.connect() as c:
            rows=c.execute('SELECT role,content FROM messages ORDER BY id DESC LIMIT ?', (limit,)).fetchall()
        return [dict(r) for r in reversed(rows)]

    def audit(self):
        with self.connect() as c:
            return [dict(r) for r in c.execute('SELECT * FROM audit ORDER BY id DESC LIMIT 100')]

    def export_markdown(self):
        def escape(s): return str(s or '').replace('|','\\|').replace('\n',' ')
        lines=['# 课序任务清单','','| 编号 | 标题 | 课程 | 截止 | 状态 |','| --- | --- | --- | --- | --- |']
        for t in self.list_tasks():
            lines.append('| '+' | '.join(escape(v) for v in [t['id'],t['title'],t['course'],t['due'],t['status']])+' |')
        return '\n'.join(lines)+'\n'
