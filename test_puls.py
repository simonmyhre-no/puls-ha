import io, json, sys, tarfile, tempfile, time, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'puls_green'))
import main as app

def pack(name,data,mode='w'):
    out=io.BytesIO()
    with tarfile.open(fileobj=out, mode=mode) as tar:
        info=tarfile.TarInfo(name)
        info.size=len(data)
        tar.addfile(info,io.BytesIO(data))
    return out.getvalue()

class TestPuls(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        app.FILE=Path(folder.name)/'puls.json'
        app.ready.clear()
        self.s=app.fresh()
        for i in range(121):
            p=100+i*.05
            app.tick(self.s,{k:[p,p+.1] for k in app.COINS},int(time.time())-8000+i*60,.007)
        self.raw=json.dumps(self.s).encode()

    def test_backup(self):
        app.initialize(pack('local_puls_green.tar.gz',pack('./data/puls.json',self.raw,'w:gz')))
        saved=json.loads(app.FILE.read_text())
        self.assertEqual(len(saved['pos']),3)
        for k in ['hist','log','samples','pos','fees','cash','start']:
            self.assertEqual(saved[k],self.s[k])
        with self.assertRaises(FileExistsError): app.initialize(None)
        self.assertEqual(saved,json.loads(app.FILE.read_text()))

    def test_invalid(self):
        with self.assertRaises(ValueError): app.initialize(b'{"wrong":true}')
        self.assertFalse(app.FILE.exists())
        self.assertFalse(app.ready.is_set())

    def test_stop(self):
        app.initialize(self.raw)
        app.update(lambda s:app.tick(s,{k:[50,51] for k in app.COINS},int(time.time()),.007))
        self.assertTrue(app.state['halt'])
        self.assertFalse(app.state['pos'])

    def test_fresh(self):
        app.initialize(None)
        self.assertEqual(app.state['total'],5000)
        self.assertTrue(app.ready.is_set())
