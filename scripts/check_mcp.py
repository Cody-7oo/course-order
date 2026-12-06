import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    root=Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as tmp:
        params=StdioServerParameters(command=sys.executable,args=[str(root/'mcp_server.py')],
            env=dict(os.environ,COURSE_DB=str(Path(tmp)/'mcp.sqlite3')))
        async with stdio_client(params) as (read,write):
            async with ClientSession(read,write) as session:
                await session.initialize()
                names={x.name for x in (await session.list_tools()).tools}
                assert {'list_tasks','propose_add_task','confirm_change','export_tasks'}<=names
                def value(result):
                    assert not result.isError,result
                    if result.structuredContent is not None:
                        structured=result.structuredContent
                        return structured.get('result',structured)
                    if not result.content:return []
                    return json.loads(result.content[0].text)
                proposed=value(await session.call_tool('propose_add_task',{'title':'MCP测试任务','due':'2026-12-10'}))
                assert value(await session.call_tool('list_tasks',{}))==[]
                done=value(await session.call_tool('confirm_change',{'token':proposed['token']}))
                assert done['ok']
                rows=value(await session.call_tool('list_tasks',{}));assert rows[0]['title']=='MCP测试任务'
                replay=await session.call_tool('confirm_change',{'token':proposed['token']});assert replay.isError
                print('PASS: actual stdio MCP initialize, tools/list, proposal, confirmation, task read, token replay rejection')

if __name__=='__main__':asyncio.run(main())
