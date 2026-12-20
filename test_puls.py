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

    def test_regimes(self):
        for rate,side in [(0,0),(.2,1),(-.2,-1)]:
            prices=[100+i*rate for i in range(24)]
            _,direction,w=app.assess(prices,.01)
            self.assertEqual(direction,side)
            self.assertEqual(w,{0:0,1:.30,-1:.15}[side])
            self.assertEqual(app.assess(prices,.01,.11)[2],w/2)
            self.assertEqual(app.assess(prices,.08)[2],0)
        self.assertEqual(app.assess([100]*23+[110],.01)[2],0)

    def test_short(self):
        s=app.fresh()
        now=int(time.time())-9000
        def step(i,p):
            app.tick(s,{k:[p,p+.01] for k in app.COINS},now+i*60,.007)
        for i in range(116): step(i,100-i*.05)
        self.assertTrue(s['pos']['BTC']['short'])
        app.initialize(json.dumps(s).encode())
        step(116,90)
        self.assertGreater(s['total'],5000)
        s['paused']=True
        step(117,90)
        self.assertFalse(s['pos'])
        self.assertAlmostEqual(s['cash'],5000+3*(750/1.007*(2-90.01/94.25*1.007)-750))
        self.assertEqual(s['log'][0][2],'Dekk short')

    def test_short_stop(self):
        s=app.fresh()
        for i in range(117):
            v=100-i*.05 if i<116 else 98
            app.tick(s,{k:[v,v+.01] for k in app.COINS},1700000000+i*60,.007)
        self.assertFalse(s['pos'])
        self.assertLess(s['total'],5000)

    def test_legacy(self):
        s=self.s
        for k in ('values','market'): s.pop(k)
        for x in s['pos'].values():
            x.pop('best',None)
            x.pop('short')
        for row in s['log']: row[-1]='Stigende trend'
        app.initialize(json.dumps(s).encode())
        self.assertEqual(app.state['pos'],s['pos'])

    def test_fx_delay(self):
        from strategy import fx_test
        data={str(100+i):100+i for i in range(24)}
        data.update({'124':150,'125':150})
        self.assertLess(fx_test(data)['result'],0)

from health import Monitor,usage

class TestHealth(unittest.TestCase):
    def setUp(self):
        self.m=Monitor()
        self.row=dict(cpu=20,available=1000,process=.2,rss=25,disk=5)

    def check(self,n,**kw):
        for _ in range(n):
            self.m.observe(dict(self.row,**kw),len(self.m.samples)*60)

    def test_debounce(self):
        self.check(2,cpu=95)
        self.check(1)
        self.assertFalse(self.m.reduced())
        self.check(3,cpu=90)
        self.assertTrue(self.m.reduced())
        self.check(6,cpu=80)
        self.check(4)
        self.assertTrue(self.m.reduced())
        self.check(1)
        self.assertFalse(self.m.reduced())
        self.assertEqual(self.m.report['extremes']['cpu'],95)

    def test_missing(self):
        self.check(3,available=300)
        self.check(6,available=None)
        self.assertTrue(self.m.reduced())
        self.assertEqual(self.m.report['extremes']['available'],300)
        self.check(5)
        self.assertFalse(self.m.reduced())
        self.assertIsNone(usage(None,(3,1)))
        self.assertEqual(usage((100,50),(200,75)),75)

    def test_disk_and_process(self):
        self.check(3,disk=.9,rss=140,process=15)
        self.assertEqual(len(self.m.report['reasons']),3)
        self.m.observe(self.row,90000)
        self.assertEqual(len(self.m.samples),1)

    def test_cadence(self):
        s=app.fresh()
        s['samples']=[[0,{}]]
        for t,w in [(0,120),(120,120),(240,60)]:
            s['ts']=t
            self.assertEqual(app.poll_interval(s,True),w)
        s.update(ts=0,pos={'BTC':{}})
        self.assertEqual(app.poll_interval(s,True),60)
