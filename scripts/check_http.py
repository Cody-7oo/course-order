"""Launch isolated server, verify HTTP contracts, never touches user data."""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError, URLError
import socket

root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    env=dict(os.environ,COURSE_DB=str(Path(tmp)/'test.sqlite3'),COURSE_PORT=str(port))
    proc=subprocess.Popen([sys.executable,str(root/'app.py')],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    base=f'http://127.0.0.1:{port}'
    try:
        for _ in range(100):
            try:
                with urlopen(base+'/api/state',timeout=.5) as r: state=json.load(r)
                break
            except (URLError,TimeoutError):time.sleep(.1)
        else:raise RuntimeError('Server failed to start')
        def post(path,data,token=state['csrf'],origin=None):
            headers={'Content-Type':'application/json','X-CSRF-Token':token}
            if origin:headers['Origin']=origin
            with urlopen(Request(base+path,data=json.dumps(data).encode(),headers=headers),timeout=5) as r:return json.load(r)
        with urlopen(base) as r:assert '课序' in r.read().decode();assert 'frame-ancestors' in r.headers['Content-Security-Policy']
        for token,origin in [('',None),(state['csrf'],'https://evil.invalid')]:
            try:post('/api/propose',{'action':'add','payload':{'title':'x'}},token,origin)
            except HTTPError as e:assert e.code==403
            else:raise AssertionError('Invalid caller accepted')
        p=post('/api/propose',{'action':'add','payload':{'title':'HTTP测试','due':'2026-12-10'}})
        with urlopen(base+'/api/state') as r:assert len(json.load(r)['tasks'])==0
        post('/api/confirm',{'token':p['token']})
        with urlopen(base+'/api/state') as r:assert len(json.load(r)['tasks'])==1
        with urlopen(base+'/api/export') as r:assert 'HTTP测试' in r.read().decode()
        try:post('/api/confirm',{'token':p['token']})
        except HTTPError as e:assert e.code==400
        else:raise AssertionError('Replay accepted')
        try:post('/api/configure-deepseek',{'key':''})
        except HTTPError as e:assert e.code==400
        else:raise AssertionError('Empty key accepted')
        post('/api/configure-deepseek',{'key':'fake-local-test-key'})
        with urlopen(base+'/api/state') as r:
            raw=r.read().decode(); configured=json.loads(raw)
            assert configured['mode']=='model'
            assert 'fake-local-test-key' not in raw
        print('PASS: HTTP health, static page, CSP, CSRF, cross-origin rejection, propose/confirm, persistence, export, replay rejection')
        print('PASS: model configuration rejects empty key, configures memory state, never returns key')
    finally:
        proc.terminate();proc.wait(timeout=10)
