"""Ask for the key locally without echoing or saving it, then start the app."""
import getpass
import os
import subprocess
import sys
from pathlib import Path

def main():
    root=Path(__file__).resolve().parents[1]
    print('课序 · DeepSeek 本机配置')
    print('密钥输入不会显示，也不会保存到文件或Git。关闭服务后，本次设置失效。')
    print('模型服务会收到你输入的消息及任务查询结果，请勿录入敏感信息。')
    key=os.environ.get('DEEPSEEK_API_KEY') or getpass.getpass('请粘贴 DeepSeek API Key，然后按回车：')
    if not key.strip():
        print('未输入密钥，退出。');return
    env=dict(os.environ,LLM_API_KEY=key.strip(),LLM_BASE_URL='https://api.deepseek.com',
             LLM_MODEL='deepseek-flash',COURSE_PORT='8768',PYTHONIOENCODING='utf-8')
    print('启动后打开 http://127.0.0.1:8768 ，按Ctrl+C停止。')
    try:
        subprocess.run([sys.executable,str(root/'app.py')],cwd=root,env=env,check=True)
    except KeyboardInterrupt:
        pass
    except subprocess.CalledProcessError:
        print('服务启动失败，请检查8768端口是否被占用。')
    finally:
        env.pop('LLM_API_KEY',None)

if __name__=='__main__':main()
