"""Optional, outbound-only export. Only the uploader thread does network I/O."""
import base64
from contextlib import closing, contextmanager
import json
import re
import sqlite3
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ('ts start day opening total bench cash peak dd fees fee count price market '
          'comparison results signals pos values cool paused daily halt base radar exitNext exitReason exitAfter orders seen fxErrors stockErrors').split()
LIMIT = 10080  # About seven days of minute samples if GitHub is offline.


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def encode(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()


def compact(records):
    """Each archive is independently readable. Omit only repeated large fields."""
    previous = {}
    for row in records:
        same = [key for key in ('radar','orders','seen','fx','base','cool')
                if key in row and row[key] == previous.get(key)]
        previous = row.copy()
        if same:
            row['carry'] = same
            for key in same:
                del row[key]
    return records


class GitHub:
    def __init__(self, owner, token):
        if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9-]{0,38}', owner):
            raise ValueError('Ugyldig eier')
        self.repo = owner + '/puls-data'
        self.token = token
        self.client = urllib.request.build_opener(NoRedirect())

    def request(self, path='', body=None):
        req = urllib.request.Request('https://api.github.com/repos/' + self.repo + path,
            data=encode(body) if body else None, method='PUT' if body else 'GET',
            headers={'Authorization': 'Bearer ' + self.token, 'User-Agent': 'Puls/1.4',
                     'Content-Type': 'application/json', 'Accept': 'application/vnd.github+json'})
        with self.client.open(req, timeout=15) as response:
            return json.loads(response.read(2000000))

    def verify(self):
        info = self.request()
        if (info.get('private') is not True or info.get('visibility') != 'private'
                or info.get('full_name', '').lower() != self.repo.lower()
                or info.get('archived') or info.get('default_branch') != 'main'):
            raise PermissionError()
        return info['id']

    def put(self, path, data, repo_id):
        endpoint = '/contents/' + path
        body = dict(message='Puls · simulering', branch='main',
                    content=base64.b64encode(encode(data)).decode())
        try:
            old = self.request(endpoint + '?ref=main')
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                raise
        else:
            if base64.b64decode(old['content']) == encode(data):
                return
            if path != 'latest.json':
                raise FileExistsError()
            body['sha'] = old['sha']
        if self.verify() != repo_id:
            raise PermissionError()
        result = self.request(endpoint, body)
        if result['content']['path'] != path:
            raise ValueError()


class Export:
    def __init__(self, options, root=Path('/data')):
        self.api = None
        self.status = dict(message='Av · lokal simulering', last=0, pending=0, dropped=0)
        owner = (options.get('github_owner') or '').strip()
        token = (options.get('github_token') or '').strip()
        if not owner and not token:
            return
        if not owner or not token.startswith('github_pat_'):
            self.status.update(message='Sjekk GitHub-eier og finmasket nøkkel')
            return
        try:
            api = GitHub(owner, token)
            self.path = root / ('sync-' + owner.lower() + '.sqlite')
            with self.db() as db:
                db.execute('CREATE TABLE IF NOT EXISTS queue (id INTEGER PRIMARY KEY AUTOINCREMENT, data BLOB)')
                db.execute('CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value INTEGER)')
                self.meta = dict(db.execute('SELECT key,value FROM meta'))
                self.status.update(last=self.meta.get('last', 0), dropped=self.meta.get('dropped', 0),
                                   pending=db.execute('SELECT count(*) FROM queue').fetchone()[0])
            self.api = api
            self.status.update(message='Venter på første overføring')
        except Exception:
            self.status.update(message='Sjekk eier og lokal lagring')

    @contextmanager
    def db(self):
        # A sqlite connection's own context manager commits but does not close.
        with closing(sqlite3.connect(self.path, timeout=1)) as db:
            with db:
                yield db

    def record(self, state, health, fx, error):
        if not self.api:
            return
        try:
            self.enqueue(state, health, fx, error)
        except Exception:
            self.status.update(message='Kunne ikke lagre måling i lokal kø')

    def enqueue(self, s, health, fx, error):
        now = int(time.time())
        row = {k: s[k] for k in FIELDS if k in s}
        row.update(at=now, version='1.6.2', health=health, fx=fx, error=error,
                   n=len(s['samples']))
        with self.db() as db:
            meta = dict(db.execute('SELECT key,value FROM meta'))
            initial = meta.get('start') != s['start']
            previous = 0 if initial else meta.get('count', 0)
            row['trades'] = s['log'][:max(0, s['count'] - previous)]
            if initial:
                row.update(hist=s['hist'], samples=s['samples'])
            elif s['samples'] and s['samples'][-1][0] > meta.get('sample', 0):
                row['samples'] = s['samples'][-1:]
            db.execute('INSERT INTO queue(data) VALUES (?)', (encode(row),))
            size = db.execute('SELECT count(*) FROM queue').fetchone()[0]
            dropped = meta.get('dropped', 0)
            if size > LIMIT:
                db.execute('DELETE FROM queue WHERE id=(SELECT min(id) FROM queue)')
                dropped += 1
            db.executemany('INSERT OR REPLACE INTO meta VALUES (?,?)',
                           [('start', s['start']), ('count', s['count']), ('dropped', dropped),
                            ('sample', s['samples'][-1][0] if s['samples'] else 0)])
        self.status.update(pending=min(size, LIMIT), dropped=dropped)

    def send(self):
        with self.db() as db:
            # Keep the same archive boundary across retries, even as new ticks arrive.
            db.execute("INSERT OR IGNORE INTO meta SELECT 'batch', max(id) FROM "
                       "(SELECT id FROM queue ORDER BY id LIMIT 60) HAVING count(*) > 0")
            rows = db.execute("SELECT id,data FROM queue WHERE id <= "
                              "(SELECT value FROM meta WHERE key='batch') ORDER BY id").fetchall()
            if not rows:
                db.execute("DELETE FROM meta WHERE key='batch'")
            latest = db.execute('SELECT data FROM queue ORDER BY id DESC LIMIT 1').fetchone()
        if not rows:
            return 60
        repo_id = self.api.verify()
        with self.db() as db:
            db.execute("INSERT OR IGNORE INTO meta VALUES ('repo',?)", (repo_id,))
            if db.execute("SELECT value FROM meta WHERE key='repo'").fetchone()[0] != repo_id:
                raise PermissionError()
        records = [json.loads(raw) for _, raw in rows]
        stamp = datetime.fromtimestamp(records[0]['at'], timezone.utc).strftime('%Y/%m/%d/%H%M%S')
        path = f'archive/{stamp}-{rows[0][0]}-{rows[-1][0]}.json'
        # Preserve the format of any queued 1.4 archive during upgrades.
        if records[0].get('version') in ('1.5.0','1.6.0','1.6.1','1.6.2'):
            compact(records)
        self.api.put(path, records, repo_id)
        summary = json.loads(latest[0])
        summary.pop('hist', None)
        summary.update(archive=path, archived_until=records[-1]['at'], dropped=self.status['dropped'])
        self.api.put('latest.json', summary, repo_id)
        now = int(time.time())
        with self.db() as db:
            db.execute('DELETE FROM queue WHERE id<=?', (rows[-1][0],))
            db.execute("DELETE FROM meta WHERE key='batch'")
            db.execute("INSERT OR REPLACE INTO meta VALUES ('last',?)", (now,))
            pending = db.execute('SELECT count(*) FROM queue').fetchone()[0]
        self.status.update(message='Synkronisert', last=now, pending=pending)
        return 60 if pending else 900

    def attempt(self):
        try:
            return self.send()
        except PermissionError:
            message = 'Stoppet · sjekk privat repo, identitet og main'
        except urllib.error.HTTPError as exc:
            message = f'GitHub {exc.code} · sjekk repo og tilgang'
        except Exception:
            message = 'Overføring feilet'
        self.status.update(message=message + ' · prøver igjen om 5 min')
        return 300

    def run(self, ready, reduced):
        ready.wait()
        while self.api:
            if reduced():
                self.status.update(message='Utsatt ved høy systembelastning')
                time.sleep(60)
            else:
                time.sleep(self.attempt())
