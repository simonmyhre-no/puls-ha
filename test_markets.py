import io
import json
import sys
import time
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'puls_green'))
import main as app
import markets as m
from migration import validate

T=int(datetime(2026,12,15,17,tzinfo=timezone.utc).timestamp())
def trend(end, v=100):
    return {str(end-timedelta(days=23-i)):v-23+i for i in range(24)}
def quote(d, price=100, side=1, score=90, prior=None):
    return dict(date='2026-12-'+str(d),mid=price,side=side,weight=.30 if side else 0,
                regime='Stigende',score=score,prior=prior,prior_date='2026-12-'+str(d-1))


class TestMarkets(unittest.TestCase):
    def setUp(self):
        self.s=app.fresh()
        self.live={k:[100,100.1] for k in m.CRYPTO}
    def step(self,t=T,**opts):
        app.tick(self.s,self.live,t,.007,**opts)

    def test_next_session(self):
        m.install(self.s,{'USDNOK':quote(15)})
        self.step()
        self.step(T+60)
        self.assertEqual(len(self.s['radar']),27)
        self.assertEqual(self.s['count'],0)
        self.live={}
        m.install(self.s,{'USDNOK':quote(16,101)})
        self.step(T+86400)
        self.assertEqual(self.s['pos']['USDNOK']['entry'],101)
        self.assertAlmostEqual(self.s['cash'],3500)
        self.assertAlmostEqual(self.s['fees'],1500-1500/1.001)
        self.assertAlmostEqual(self.s['total'],5000-self.s['fees'])
        app.set_pause(self.s,True)
        self.step(T+86500)
        self.assertIn('USDNOK',self.s['exitNext'])
        app.set_pause(self.s,False)
        m.install(self.s,{'USDNOK':quote(17,102)})
        self.step(T+172800)
        self.assertFalse(self.s['pos'])

    def test_no_retroactive_entry(self):
        m.install(self.s,{'USDNOK':quote(14)})
        self.step()
        m.install(self.s,{'USDNOK':quote(15)})
        self.step(T+3600)
        self.assertEqual(self.s['count'],0)

    def test_one_budget_ranked(self):
        m.install(self.s,{k:quote(15,score=i) for i,k in enumerate(m.FX)})
        self.step()
        m.install(self.s,{k:quote(16) for k in m.FX})
        self.step(T+86400)
        self.assertEqual(set(self.s['pos']),set(m.FX[1:]))
        self.assertAlmostEqual(self.s['cash'],500)
        self.assertAlmostEqual(self.s['bench'],5000/1.007*100/100.1)
        self.assertLessEqual(sum(x['qty']*x['entry'] for x in self.s['pos'].values()),4500)

    def test_reduced_no_extra_entries(self):
        m.install(self.s,{k:quote(15) for k in m.DAILY})
        self.step(stock_enabled=True)
        m.install(self.s,{k:quote(16) for k in m.DAILY})
        self.step(T+86400,reduced=True,stock_enabled=True)
        self.assertFalse(self.s['pos'])
        self.assertFalse(self.s['orders'])

    def test_legacy_migration_and_gap(self):
        self.live={k:[100,100.1] for k in m.CORE}
        self.step()
        for key in ['orders','seen','exitNext','radar']: self.s.pop(key)
        self.s['signals']={k:'Avventer' for k in m.CORE}
        self.s=validate(self.s,app.fresh())
        for i in range(120):
            self.live['XRP']=[100+i/5,100.1+i/5]
            self.step(T+(i+1)*60)
        self.assertIn('XRP',self.s['pos'])
        del self.live['XRP']
        app.set_pause(self.s,True)
        self.step(T+7260)
        self.assertTrue(self.s['radar']['XRP']['stale'])
        self.assertIn('XRP',self.s['pos'])
        self.live['XRP']=[120,121]
        self.step(T+7320)
        self.assertFalse(self.s['pos'])

    def test_split_and_fee(self):
        for i in range(3):
            m.install(self.s,{'NVDA':quote(15+i,price=50 if i==2 else 100,prior=50 if i==2 else 100)})
            self.step(T+i*86400,stock_enabled=True)
        self.assertAlmostEqual(self.s['total'],5000-1500+1500/1.0025)
        self.assertEqual(self.s['pos']['NVDA']['entry'],50)
        validate(json.loads(json.dumps(self.s)),app.fresh())

    def test_daily_history(self):
        self.assertTrue(m.observation('GBPUSD',trend(date(2026,12,15)),T)['weight'])
        for d in [date(2026,12,1),date(2026,12,16)]:
            with self.assertRaises(ValueError): m.observation('GBPUSD',trend(d),T)

    def test_fx_units(self):
        body=b'BASE_CUR;QUOTE_CUR;OBS_VALUE;UNIT_MULT;TIME_PERIOD\nUSD;NOK;10;0;2026-12-15\nEUR;NOK;11;0;2026-12-15\nGBP;NOK;12;0;2026-12-15'
        with patch('urllib.request.urlopen', return_value=io.BytesIO(body)):
            rates=m.currencies()
        self.assertEqual(rates['GBPUSD']['2026-12-15'],1.2)
        self.assertEqual(rates['EURUSD']['2026-12-15'],1.1)

    def test_adjusted_close_no_lookahead(self):
        with patch('urllib.request.build_opener') as client:
            client.return_value.open.return_value=io.BytesIO(b'[{"date":"2026-12-15","adjusted_close":2}]')
            self.assertEqual(m.stock('AAPL','test',date(2026,12,16),{'2026-12-14':10,'2026-12-16':12}),{'2026-12-15':20})

    def test_quota(self):
        class Done(BaseException): pass
        def wait(t):
            if t>3: raise Done()
        data=trend(date(2026,12,15))
        with patch.object(m,'currencies',return_value={k:data for k in m.FX}),patch.object(m,'stock',return_value=data) as fetch:
            for _ in range(2):
                with self.assertRaises(Done):
                    m.daily_worker(Ready(),lambda:self.s,lambda fn:fn(self.s),
                                   lambda:False,'test',wait,lambda:T,lambda fx:None)
            self.assertEqual(fetch.call_count,16)
            self.step(stock_enabled=True)
            self.assertEqual(len(self.s['price']),27)

    def test_compact_roundtrip(self):
        from puls_sync import compact
        rows=[dict(radar={'k':i//3},market={},signals={},price={'k':i}) for i in range(10)]
        packed=compact(json.loads(json.dumps(rows)))
        for i,row in enumerate(packed):
            for k in row.pop('carry',[]): row[k]=packed[i-1][k]
        self.assertEqual(rows,packed)

    def test_new_entries_frozen_when_held_quote_missing(self):
        self.step()
        self.s['pos']['XRP']=dict(entry=100,qty=1)
        self.s['cash']-=100
        del self.live['XRP']
        for i in range(120):
            self.live['ADA']=[100+i/5,100.1+i/5]
            self.step(T+(i+1)*60)
        self.assertEqual(set(self.s['pos']),{'XRP'})
        self.assertEqual(self.s['signals']['ADA'],'Venter på verdsetting')

    def test_daily_loss_stops_all(self):
        m.install(self.s,{'EURUSD':quote(15)})
        self.step()
        m.install(self.s,{'EURUSD':quote(16)})
        self.step(T+86400)
        m.install(self.s,{'EURUSD':quote(17,70)})
        self.step(T+172800)
        self.assertTrue(self.s['daily'])
        self.assertFalse(self.s['orders'])
        self.assertEqual(self.s['exitNext'],['EURUSD'])
        self.assertEqual(self.s['count'],1)
        m.install(self.s,{'EURUSD':quote(18,65)})
        self.step(T+3*86400)
        self.assertFalse(self.s['pos'])
        self.assertAlmostEqual(self.s['log'][0][3],1500/1.001*.65)
        self.assertEqual(self.s['log'][0][-1],'Pause eller tapsgrense')

class Ready:
    def wait(self): pass
