import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'puls_green'))
import main
import strategy

T=1797354000
PULL=[97]+[100]*20+[98,96,97]
BREAK=[100]*22+[100,103]
MOM=[104,102]+[100]*18+[100.5,101,101.5,102]
LIVE={k:[100,100] for k in main.CORE}


def simulate(prices, reduced=False, gap=0):
    s=main.fresh()
    # Exercise the actual sampling pipeline with a two-sided order book.
    for index,v in enumerate(prices):
        t=T-6900+index*300
        if index:
            for offset in (240,180,120,60):
                last=prices[index-1]
                main.tick(s,dict(LIVE,BTC=[last-gap,last+gap]),t-offset,.007,reduced)
        main.tick(s,dict(LIVE,BTC=[v-gap,v+gap]),t,.007,reduced)
    return s


class TestMulti(unittest.TestCase):
    def test_entries(self):
        for name,prices in [('Rekyl',PULL),('Utbrudd',BREAK),('Momentum',MOM)]:
            with self.subTest(name=name):
                s=simulate(prices)
                self.assertEqual(s['pos']['BTC']['model'],name)
                self.assertFalse(s['shadow']['pos'])
                self.assertEqual(s['comparison']['trend']['total'],5000)
                self.assertLess(s['comparison']['active']['total'],5000)
                self.assertEqual(s['count'],1)

    def test_restart_exit(self):
        s=json.loads(json.dumps(simulate(PULL)))
        main.tick(s,LIVE,T+180,.007)
        main.tick(s,LIVE,T+300,.007)
        self.assertEqual(s['log'][0][-1],'Signal utløpt')
        self.assertAlmostEqual(s['results']['Rekyl'][0],100/97*.993/1.007-1)
        self.assertEqual(s['comparison']['active']['count'],2)
        self.assertEqual(s['comparison']['trend']['count'],0)
        self.assertEqual(s['shadow']['cash'],5000)

    def test_protection(self):
        for s in (simulate(PULL,True),simulate(PULL,gap=2),simulate([100]*23+[110])):
            self.assertFalse(s['pos'])
        s=simulate(PULL)
        main.set_pause(s,True,T+65)
        main.tick(s,LIVE,T+120,.007)
        self.assertFalse(s['pos'])
        self.assertTrue(s['shadow']['paused'])

    def test_allocation(self):
        for n,ret,expected in [(9,.1,1),(10,.1,1.25),(15,-.1,.75)]:
            self.assertEqual(strategy.scale({'Trend':[ret]*n},'Trend'),expected)

    def test_daily_delay(self):
        s=main.fresh()
        def step(day):
            s['book']={'USDNOK':dict(date='2026-12-'+str(day),prices=PULL,mid=97,regime='Sidelengs',
                                    side=0,weight=0,score=0)}
            main.tick(s,LIVE,T+(day-15)*86400,.007)
        step(15)
        self.assertFalse(s['pos'])
        self.assertEqual(s['orders']['USDNOK']['model'],'Rekyl')
        step(16)
        self.assertEqual(s['pos']['USDNOK']['model'],'Rekyl')
        self.assertFalse(s['shadow']['pos'])

    def test_upgrade(self):
        s=main.fresh()
        s.update(cash=4000,total=4900,fees=10,count=4,pos={'BTC':dict(entry=100,qty=9)})
        main.tick(s,LIVE,T,.007)
        self.assertEqual(s['comparison']['base'],4900)
        self.assertEqual(s['comparison']['active']['fees'],0)
        self.assertIsNot(s['pos']['BTC'],s['shadow']['pos']['BTC'])
        self.assertEqual(s['comparison']['active'],s['comparison']['trend'])

    def test_capture(self):
        s=main.fresh()
        for i,v in enumerate([99,100,105]):
            main.tick(s,{k:[v,v] for k in main.CORE},T+86400*i,.007)
            c=s['comparison']
            if i<2: self.assertIsNone(c['active']['capture'])
        self.assertAlmostEqual(c['up'],.05)
        self.assertEqual(c['active']['capture'],0)

    def test_conflicting_signals(self):
        s=simulate([100]*21+[98,96,97])
        self.assertTrue(s['pos']['BTC']['short'])
        self.assertEqual(s['pos']['BTC']['model'],'Trend')
        self.assertEqual(s['shadow']['cash'],s['cash'])
