import json
from urllib.error import HTTPError
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import Store,now
from agent import chat,model_call

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.store=Store(Path(self.tmp.name)/'test.sqlite3')
    def tearDown(self):self.tmp.cleanup()
    def add(self,**kwargs):
        p=self.store.propose('add',dict(title='实验报告',**kwargs));return self.store.confirm(p['token'])['task_id']
    def test_proposal_does_not_write_task(self):
        self.store.propose('add',{'title':'待确认'});self.assertEqual(self.store.list_tasks(),[])
    def test_confirm_writes_and_audits(self):
        i=self.add();self.assertEqual(self.store.list_tasks()[0]['id'],i);self.assertEqual(len(self.store.audit()),1)
    def test_token_cannot_replay(self):
        p=self.store.propose('add',{'title':'x'});self.store.confirm(p['token'])
        with self.assertRaises(ValueError):self.store.confirm(p['token'])
        self.assertEqual(len(self.store.list_tasks()),1)
    def test_expired_token(self):
        p=self.store.propose('add',{'title':'x'})
        with self.store.connect() as c:c.execute("UPDATE pending SET expires_at='2000-01-01' WHERE token=?",(p['token'],))
        with self.assertRaises(ValueError):self.store.confirm(p['token'])
    def test_invalid_date_rejected(self):
        for due in ['2026-02-30','2026-2-01','明天',5]:
            with self.subTest(due=due),self.assertRaises(ValueError):self.store.propose('add',{'title':'x','due':due})
    def test_blank_and_long_title_rejected(self):
        for title in ['', '   ', '字'*201, 3]:
            with self.subTest(title=title),self.assertRaises(ValueError):self.store.propose('add',{'title':title})
    def test_leap_day_valid(self):self.add(due='2028-02-29')
    def test_missing_task_rejected(self):
        with self.assertRaises(ValueError):self.store.propose('complete',{'task_id':999})
    def test_complete(self):
        i=self.add();p=self.store.propose('complete',{'task_id':i});self.store.confirm(p['token']);self.assertEqual(self.store.overview()['done'],1)
    def test_reschedule(self):
        i=self.add();p=self.store.propose('reschedule',{'task_id':i,'due':'2026-12-12'});self.store.confirm(p['token']);self.assertEqual(self.store.list_tasks()[0]['due'],'2026-12-12')
    def test_clear_due(self):
        i=self.add(due='2026-12-12');p=self.store.propose('reschedule',{'task_id':i,'due':None});self.store.confirm(p['token']);self.assertIsNone(self.store.list_tasks()[0]['due'])
    def test_sql_input_is_data(self):
        p=self.store.propose('add',{'title':"'); DROP TABLE tasks; --"});self.store.confirm(p['token']);self.assertEqual(len(self.store.list_tasks()),1)
    def test_filter(self):
        self.add();self.assertEqual(len(self.store.list_tasks('todo')),1);self.assertEqual(self.store.list_tasks('done'),[])
        with self.assertRaises(ValueError):self.store.list_tasks('garbage')
    def test_markdown_escape(self):
        p=self.store.propose('add',{'title':'a|b\nc'});self.store.confirm(p['token']);self.assertIn('a\\|b c',self.store.export_markdown())
    def test_persistence(self):
        self.add();self.assertEqual(len(Store(self.store.path).list_tasks()),1)
    def test_history_limit(self):
        for i in range(15):self.store.save_message('user',str(i))
        self.assertEqual(self.store.history(2),[{'role':'user','content':'13'},{'role':'user','content':'14'}])
    @patch.dict('os.environ',{},clear=True)
    def test_rules_propose_no_write(self):
        r=chat(self.store,'新增作业：数据库实验；截止：2026-12-10');self.assertEqual(r['mode'],'rules');self.assertEqual(self.store.list_tasks(),[]);self.store.confirm(r['proposals'][0]['token']);self.assertEqual(len(self.store.list_tasks()),1)
    @patch.dict('os.environ',{},clear=True)
    def test_rules_list(self):self.assertIn('暂无',chat(self.store,'查看作业')['reply'])
    @patch.dict('os.environ',{},clear=True)
    def test_rules_do_not_guess(self):self.assertEqual(chat(self.store,'请替我删除整个电脑')['proposals'],[])
    @patch.dict('os.environ',{'LLM_API_KEY':'test','LLM_BASE_URL':'https://example.invalid/v1','LLM_MODEL':'test'},clear=True)
    @patch('agent.model_call')
    def test_model_tool_confirmation(self,mock):
        mock.side_effect=[{'role':'assistant','content':None,'tool_calls':[{'id':'c1','type':'function','function':{'name':'propose_change','arguments':json.dumps({'action':'add','payload':{'title':'模型任务'}})}}]}, {'role':'assistant','content':'请确认'}]
        result=chat(self.store,'帮我新增模型任务');self.assertEqual(len(result['proposals']),1);self.assertEqual(self.store.list_tasks(),[])
    @patch.dict('os.environ',{'LLM_API_KEY':'test','LLM_BASE_URL':'https://example.invalid/v1','LLM_MODEL':'test'},clear=True)
    @patch('agent.model_call',side_effect=TimeoutError())
    def test_model_error_does_not_leak(self,mock):
        r=chat(self.store,'你好');self.assertIn('暂时不可用',r['reply']);self.assertNotIn('LLM_API_KEY',r['reply'])
    def test_overdue_excludes_done(self):
        i=self.add(due='2000-01-01');self.assertEqual(self.store.overview()['overdue'],1);self.store.confirm(self.store.propose('complete',{'task_id':i})['token']);self.assertEqual(self.store.overview()['overdue'],0)
    @patch.dict('os.environ',{'LLM_API_KEY':'fake-test-key','LLM_BASE_URL':'https://api.deepseek.com','LLM_MODEL':'deepseek-flash'},clear=True)
    @patch('agent.urlopen')
    def test_deepseek_non_thinking_payload(self,mock):
        mock.return_value.__enter__.return_value.read.return_value=b'{"choices":[{"message":{"role":"assistant","content":"ok"}}]}'
        self.assertEqual(model_call([{'role':'user','content':'hello'}])['content'],'ok')
        req=mock.call_args.args[0]
        self.assertEqual(req.full_url,'https://api.deepseek.com/chat/completions')
        self.assertEqual(json.loads(req.data)['thinking'],{'type':'disabled'})
    @patch.dict('os.environ',{'LLM_API_KEY':'fake-test-key','LLM_BASE_URL':'https://example.invalid/v1','LLM_MODEL':'test'},clear=True)
    @patch('agent.urlopen')
    def test_other_provider_has_no_deepseek_fields(self,mock):
        mock.return_value.__enter__.return_value.read.return_value=b'{"choices":[{"message":{"role":"assistant","content":"ok"}}]}'
        model_call([{'role':'user','content':'hello'}])
        self.assertNotIn('thinking',json.loads(mock.call_args.args[0].data))
    @patch.dict('os.environ',{'LLM_API_KEY':'fake-test-key','LLM_BASE_URL':'https://api.deepseek.com','LLM_MODEL':'deepseek-flash'},clear=True)
    @patch('agent.model_call',side_effect=HTTPError('https://api.deepseek.com',401,'Unauthorized',{},None))
    def test_auth_error_reports_safe_status(self,mock):
        result=chat(self.store,'连接测试')
        self.assertIn('401',result['reply'])
        self.assertIn('密钥认证失败',result['reply'])
        self.assertNotIn('fake-test-key',result['reply'])

if __name__=='__main__':unittest.main()
