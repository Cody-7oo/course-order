"""Local-only HTTP server; no credentials in browser storage."""
import json
import os
import secrets
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from core import Store
from agent import chat, model_config

ROOT=Path(__file__).resolve().parent
SESSION=secrets.token_urlsafe(32)
STORE=Store()

class Handler(BaseHTTPRequestHandler):
    server_version='CourseTask/0.1'
    def send(self,status,data,kind='application/json; charset=utf-8'):
        if isinstance(data,(dict,list)):data=json.dumps(data,ensure_ascii=False).encode()
        elif isinstance(data,str):data=data.encode()
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers(); self.wfile.write(data)

    def valid_host(self):
        return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')

    def do_GET(self):
        if not self.valid_host(): return self.send(403,{'error':'仅允许本机访问'})
        path=urlparse(self.path).path
        if path=='/api/state':
            return self.send(200,dict(tasks=STORE.list_tasks(),overview=STORE.overview(),
                 mode='model' if model_config() else 'rules',csrf=SESSION,history=STORE.history(30)))
        if path=='/api/audit':return self.send(200,STORE.audit())
        if path=='/api/export':return self.send(200,STORE.export_markdown(),'text/markdown; charset=utf-8')
        files={'/':'index.html','/app.js':'app.js','/style.css':'style.css'}
        if path not in files:return self.send(404,{'error':'页面不存在'})
        kind={'/':'text/html; charset=utf-8','/app.js':'text/javascript; charset=utf-8','/style.css':'text/css; charset=utf-8'}[path]
        return self.send(200,(ROOT/'static'/files[path]).read_bytes(),kind)

    def do_POST(self):
        if not self.valid_host():return self.send(403,{'error':'仅允许本机访问'})
        origin=self.headers.get('Origin')
        allowed=(f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}')
        if origin and origin not in allowed:return self.send(403,{'error':'来源不允许'})
        if not secrets.compare_digest(self.headers.get('X-CSRF-Token',''),SESSION):
            return self.send(403,{'error':'请刷新页面后重试'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size<1 or size>20000:raise ValueError('请求体大小不正确')
            if 'application/json' not in self.headers.get('Content-Type',''):raise ValueError('请发送JSON')
            body=json.loads(self.rfile.read(size))
            if not isinstance(body,dict):raise ValueError('请求必须为对象')
            path=urlparse(self.path).path
            if path=='/api/configure-deepseek':
                key=body.get('key')
                if not isinstance(key,str) or not key.strip() or len(key)>512 or any(ord(x)<32 for x in key):
                    raise ValueError('密钥为空或含无效字符，请重新粘贴')
                os.environ['LLM_API_KEY']=key.strip()
                os.environ['LLM_BASE_URL']='https://api.deepseek.com'
                os.environ['LLM_MODEL']='deepseek-flash'
                result={'ok':True,'message':'已在本次服务内存中配置；尚未验证连接。'}
            elif path=='/api/propose':result=STORE.propose(body.get('action'),body.get('payload'))
            elif path=='/api/confirm':result=STORE.confirm(body.get('token'))
            elif path=='/api/chat':result=chat(STORE,body.get('message'))
            else:return self.send(404,{'error':'接口不存在'})
            self.send(200,result)
        except (ValueError,TypeError,KeyError,UnicodeError) as e:self.send(400,{'error':str(e)})
        except Exception:
            logging.exception('Request failed')
            self.send(500,{'error':'服务异常，请稍后重试'})

def run():
    port=int(os.environ.get('COURSE_PORT','8767'))
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    print(f'课序已启动：http://127.0.0.1:{port}  Ctrl+C停止',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=='__main__':run()
