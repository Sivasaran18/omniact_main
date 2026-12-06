import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import storage
import ecosystem_core as core
from ecosystem_documents import create_doc,read_doc,document_path
from ecosystem_google import email_message, check_dates
from ecosystem_browser import validate_url
from ecosystem_sandbox import run_python


class EcosystemTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old_db=storage.DB
        storage.DB=Path(self.tmp.name)/'t.db'
        self.addCleanup(setattr,storage,'DB',self.old_db)
        self.old_workspace=os.environ.get('TASKPILOT_WORKSPACE')
        os.environ['TASKPILOT_WORKSPACE']=str(Path(self.tmp.name)/'ws')
        def restore():
            if self.old_workspace is None: os.environ.pop('TASKPILOT_WORKSPACE',None)
            else: os.environ['TASKPILOT_WORKSPACE']=self.old_workspace
        self.addCleanup(restore)

    def test_memory_persists_and_isolated(self):
        self.assertTrue(core.remember('u1','language','Tanglish')['ok'])
        self.assertEqual(core.recall('u1','language')[0]['value'],'Tanglish')
        self.assertEqual(core.recall('u2'),[])
        self.assertTrue(core.forget('u1','language')['deleted'])
        self.assertEqual(core.recall('u1'),[])

    def test_memory_blocks_secrets(self):
        self.assertFalse(core.remember('u1','password','abc123')['ok'])
        self.assertFalse(core.remember('u1','random','my API key is 123')['ok'])

    def test_approval_one_shot_no_replay(self):
        data=core.queue_action('u1','gmail_send',{'to':'a@b.com','subject':'hi','body':'test'},'send to a@b.com')
        calls=[]
        def exec_ok(a,p,u):
            calls.append((a,p,u)); return {'ok':True,'sent':True}
        self.assertTrue(data['queued'])
        self.assertFalse(data['executed'])
        self.assertEqual(len(calls),0)
        first=core.execute_approved('u1',data['approval_id'],exec_ok)
        self.assertTrue(first['ok'])
        second=core.execute_approved('u1',data['approval_id'],exec_ok)
        self.assertFalse(second['ok'])
        self.assertEqual(len(calls),1)

    def test_approval_isolated_rejected(self):
        x=core.queue_action('u1','sandbox_python',{'code':'print(1)'},'run')
        self.assertFalse(core.execute_approved('u2',x['approval_id'],lambda *x:{'ok':True})['ok'])
        self.assertTrue(core.reject_action('u1',x['approval_id']))
        self.assertFalse(core.execute_approved('u1',x['approval_id'],lambda *x:{'ok':True})['ok'])

    def test_create_read_docx(self):
        try:
            result=create_doc('u1','reports/study.docx','# Study Plan\n## Day 1\nLearn React Native')
        except ModuleNotFoundError:
            self.skipTest('optional docx missing')
        self.assertTrue(result['verified'])
        data=read_doc('u1','reports/study.docx')
        self.assertIn('Learn React Native',data['text'])
        self.assertFalse(create_doc('u1','reports/study.docx','repeat')['ok'])

    def test_create_read_pdf(self):
        try:
            result=create_doc('u1','demo.pdf','# Hello\nThis is a demo')
        except ModuleNotFoundError:
            self.skipTest('optional reportlab/pypdf missing')
        self.assertTrue(result['verified'])
        self.assertIn('This is a demo',read_doc('u1','demo.pdf')['text'])

    def test_doc_path_traversal(self):
        with self.assertRaises(ValueError): document_path('u1','../outside.pdf','pdf')
        with self.assertRaises(ValueError): document_path('u1','/tmp/secret.pdf','pdf')

    def test_google_email_validation(self):
        self.assertTrue(email_message('test@example.com','Hello','Message'))
        with self.assertRaises(ValueError): email_message('bad\nBCC:x@y.com','Subject','test')
        with self.assertRaises(ValueError): check_dates('2026-11-18T10:00:00','2026-11-18T11:00:00')
        check_dates('2026-11-18T10:00:00+05:30','2026-11-18T11:00:00+05:30')

    def test_browser_restricted_host(self):
        os.environ['TASKPILOT_BROWSER_HOSTS']='example.com'
        self.addCleanup(os.environ.pop,'TASKPILOT_BROWSER_HOSTS',None)
        with patch('socket.getaddrinfo',return_value=[(2,1,6,'',('93.184.215.14',443))]):
            self.assertTrue(validate_url('https://example.com/about'))
        with self.assertRaises(ValueError): validate_url('https://evil.example/path')
        with self.assertRaises(ValueError): validate_url('http://example.com/')
        with patch('socket.getaddrinfo',return_value=[(2,1,6,'',('127.0.0.1',443))]):
            with self.assertRaises(ValueError):validate_url('https://example.com/')

    def test_docker_command_is_hardened(self):
        from subprocess import CompletedProcess
        with patch('subprocess.run',return_value=CompletedProcess([],0,'1\n','')) as mock_run:
            result=run_python('print(1)')
            args=mock_run.call_args.args[0]
            self.assertTrue(result['ok'])
            self.assertIn('--network',args)
            self.assertEqual(args[args.index('--network')+1],'none')
            self.assertIn('--read-only',args)
            self.assertIn('--cap-drop',args)
            self.assertNotIn('-v',args)

if __name__=='__main__': unittest.main()
