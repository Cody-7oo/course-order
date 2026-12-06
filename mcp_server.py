"""Optional MCP adapter, official SDK v1.x stdio transport."""
from mcp.server.fastmcp import FastMCP
from core import Store

mcp=FastMCP('课序作业管家')
store=Store()

@mcp.tool()
def list_tasks(status: str='all') -> list[dict]:
    """读取任务，status为all、todo或done。"""
    return store.list_tasks(status)

@mcp.tool()
def propose_add_task(title: str, course: str='', due: str|None=None, notes: str='') -> dict:
    """生成新增任务确认单，不写入任务。日期YYYY-MM-DD。"""
    return store.propose('add',dict(title=title,course=course,due=due,notes=notes))

@mcp.tool()
def propose_complete_task(task_id: int) -> dict:
    """生成标为完成的确认单，不直接修改任务。"""
    return store.propose('complete',dict(task_id=task_id))

@mcp.tool()
def propose_reschedule(task_id: int, due: str|None=None) -> dict:
    """生成修改截止日期的确认单。"""
    return store.propose('reschedule',dict(task_id=task_id,due=due))

@mcp.tool()
def confirm_change(token: str) -> dict:
    """执行确认单。客户端必须先向用户展示内容并取得用户确认。"""
    return store.confirm(token)

@mcp.tool()
def export_tasks() -> str:
    """返回Markdown任务清单。"""
    return store.export_markdown()

if __name__=='__main__':mcp.run(transport='stdio')
