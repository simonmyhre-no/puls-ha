import base64
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).parent / 'puls_green'))
import main
import puls_sync as sync


class SyncTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.options = dict(github_owner='example', github_token='github_pat_' + 'test')
        self.info = dict(private=True, visibility='private', full_name='example/puls-data',
                         id=123, default_branch='main')
        self.store = {}
        self.s = main.fresh()
        main.tick(self.s, {k:[100,101] for k in main.COINS}, 1780000000, .007)
        self.s.update(count=1, log=[[1780000000,'BTC','Kjøp',100,.7,'Test']])
        self.connect()

    def connect(self):
        self.e = sync.Export(self.options, self.root)
        self.e.api.request = self.request

    def request(self, path='', body=None):
        if not path:
            return self.info
        key = path.split('?')[0]
        if body:
            if key in self.store and body.get('sha') != 'previous':
                raise ValueError()
            self.store[key] = body['content']
            return dict(content=dict(path=key[len('/contents/'):]))
        if key not in self.store:
            raise HTTPError('mock', 404, 'missing', {}, None)
        return dict(content=self.store[key], sha='previous')

    def capture(self):
        self.e.record(self.s, dict(at=1780000000), {}, '')

    def test_queue_connection_closed(self):
        with self.e.db() as db:
            db.execute('SELECT 1')
        with self.assertRaises(sync.sqlite3.ProgrammingError):
            db.execute('SELECT 1')

    def test_optional(self):
        for opts in [{}, dict(github_owner='example'), dict(self.options, github_owner='../bad'),
                     dict(self.options, github_token='classic')]:
            self.assertIsNone(sync.Export(opts, self.root).api)

    def test_private_required(self):
        self.capture()
        self.info.update(private=False, visibility='public')
        self.assertEqual(self.e.attempt(), 300)
        self.assertFalse(self.store)
        self.assertEqual(self.e.status['pending'], 1)

    def test_privacy_rechecked_before_write(self):
        self.capture()
        with patch.object(self.e.api,'verify',side_effect=[123,PermissionError()]):
            self.assertEqual(self.e.attempt(),300)
        self.assertFalse(self.store)

    def test_first_and_incremental(self):
        self.s['github_token'] = self.options['github_token']
        self.capture()
        self.capture()
        self.assertEqual(self.e.send(),900)
        latest = json.loads(base64.b64decode(self.store['/contents/latest.json']))
        rows = json.loads(base64.b64decode(self.store['/contents/'+latest['archive']]))
        self.assertEqual(latest['version'],'1.6.2')
        self.assertIn('radar', rows[1]['carry'])
        self.assertNotIn('sides', latest)
        self.assertEqual(rows[0]['hist'], self.s['hist'])
        self.assertEqual(rows[0]['trades'], self.s['log'])
        self.assertEqual(rows[1]['trades'], [])
        self.assertNotIn('hist', latest)
        self.assertNotIn(self.options['github_token'], json.dumps([rows,latest,self.e.status]))
        self.s['total'] = 5200
        self.capture()
        self.e.send()
        self.assertEqual(json.loads(base64.b64decode(self.store['/contents/latest.json']))['total'],5200)
        self.assertEqual(self.e.status['pending'],0)

    def test_resume_partial_failure(self):
        self.capture()
        def fail_latest(path, data, repo_id):
            if path == 'latest.json':
                raise TimeoutError()
            sync.GitHub.put(self.e.api, path, data, repo_id)
        self.e.api.put = fail_latest
        self.assertEqual(self.e.attempt(), 300)
        self.assertEqual(len(self.store), 1)
        self.connect()
        self.assertEqual(self.e.status['pending'],1)
        self.capture()
        self.assertEqual(self.e.send(),60)
        self.assertEqual(len(self.store), 2)
        self.assertEqual(self.e.status['pending'],1)
        self.assertEqual(self.e.send(),900)
        self.assertEqual(self.e.status['pending'],0)

    def test_replaced_repository(self):
        self.capture()
        self.e.send()
        self.connect()
        self.info.update(id=124)
        self.capture()
        self.assertEqual(self.e.attempt(),300)
        self.assertEqual(len(self.store),2)

    def test_bounded_queue(self):
        with patch.object(sync, 'LIMIT', 2):
            for _ in range(3):
                self.capture()
        self.connect()
        self.assertEqual(self.e.status['pending'],2)
        self.assertEqual(self.e.status['dropped'],1)

    def test_redirect_blocked(self):
        self.assertIsNone(sync.NoRedirect().redirect_request(None,None,302,'',{},'https://example.org'))
