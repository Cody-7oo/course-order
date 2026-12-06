"""Append an actual event; does not accept a user-supplied date."""
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
event={'at':datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(), 'actor':'卓均浩',
       'event':sys.argv[1],'details':sys.argv[2] if len(sys.argv)>2 else ''}
with (Path(__file__).parent/'progress.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(event,ensure_ascii=False)+'\n')
print(event['at'],event['event'])
