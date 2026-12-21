"""Synthetic execution checks. No network requests or customer data."""
import json
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent / 'puls_green'))
import main
import markets
from strategy import quote_guard
from test_markets import Ready, quote, trend

T = int(datetime(2026, 12, 15, 17, tzinfo=markets.OSLO).timestamp())
LIVE = {k: [100, 100.1] for k in markets.CORE}


def play(pairs):
    state = main.fresh()
    for i in range(5 * (len(pairs) - 1) + 1):
        main.tick(state, dict(LIVE, BTC=pairs[i // 5]), T + 60 * i, .007)
    return state


class TestQuotes(unittest.TestCase):
    def test_temporary_narrowing(self):
        # Almost unchanged bid, ask falls. Mid-price alone looks bearish.
        pairs = [[100, 108]] * 21 + [[100, 100.5]] * 3
        self.assertTrue(main.assess([sum(p)/2 for p in pairs], .019)[2])
        s = play(pairs)
        self.assertEqual(s['signals']['BTC'], 'Vanligvis stor spread')
        self.assertFalse(s['pos'])
        self.assertFalse(s['shadow']['pos'])

    def test_one_side_only(self):
        # Both move over the entire period, only the bid moves at the end.
        pairs = [[100+i*.25, 100.1+i*.25] for i in range(20)]
        pairs.extend([[105,107],[105.5,107],[106,107],[106.9,107]])
        s = play(pairs)
        self.assertFalse(s['pos'])
        self.assertFalse(s['shadow']['pos'])
        self.assertIn('bekrefter ikke',s['signals']['BTC'])

    def test_time_horizons_and_directions(self):
        for name, steps in (('Rekyl',1), ('Trend',3), ('Utbrudd',4), ('Momentum',4)):
            for side in (1,-1):
                with self.subTest(name=name, side=side):
                    pairs = [[100,101]] * 24
                    pairs[-steps-1] = [100-side,101-side]
                    self.assertIsNone(quote_guard(pairs,name,side)[1])
                    pairs[-steps-1] = [100,101-side]
                    self.assertIsNotNone(quote_guard(pairs,name,side)[1])

    def test_only_new_samples_can_open(self):
        pairs = [[100+i*.3,100.1+i*.3] for i in range(23)] + [[105,109]]
        s = play(pairs)
        self.assertFalse(s['pos'])
        for i in range(1,5):
            main.tick(s,dict(LIVE,BTC=[107,107.1]),T+6900+60*i,.007)
            self.assertFalse(s['pos'])
        main.tick(s,dict(LIVE,BTC=[107,107.1]),T+7200,.007)
        self.assertIn('BTC',s['pos'])
        self.assertIn('BTC',s['shadow']['pos'])
        self.assertEqual(len(s['sides']),24)

    def test_legacy_and_live_stop(self):
        s = play([[100+i*.3,100.1+i*.3] for i in range(24)])
        for portfolio in (s, s['shadow']):
            portfolio.pop('sides')
            portfolio.pop('exitReason')
        s['comparison'].pop('guardSince')
        before = json.loads(json.dumps(s))
        s = json.loads(json.dumps(s))
        main.tick(s,dict(LIVE,BTC=[106.9,107]),T+6960,.007)
        for key in ('start','cash','hist','count','fees','log'):
            self.assertEqual(before[key],s[key])
        self.assertEqual(before['comparison']['start'],s['comparison']['start'])
        self.assertEqual(s['comparison']['guardSince'],T+6960)
        self.assertEqual(s['radar']['BTC']['quoteCount'],0)
        main.tick(s,dict(LIVE,BTC=[90,99]),T+7020,.007)
        self.assertEqual(s['log'][0][-1],'Stopp ved tap')
        self.assertFalse(s['shadow']['pos'])

    def test_gap(self):
        s = play([[100,101]]*24)
        main.tick(s,LIVE,T+6900+181,.007)
        self.assertEqual(s['radar']['BTC']['quoteCount'],1)
        self.assertEqual(len(s['shadow']['sides']),1)


class TestDaily(unittest.TestCase):
    def test_fixing_and_early_close(self):
        for key,hour in [('EURUSD',14),('EQNR',13),('QQQ',18)]:
            t = int(datetime(2026,12,15,hour,tzinfo=markets.OSLO).timestamp())
            self.assertEqual(main.next_day(key,t-1),'2026-12-15')
            self.assertEqual(main.next_day(key,t),'2026-12-16')

    def test_protective_exits_wait_and_survive_restart(self):
        for prices, cause in [([100,100,93],'Stopp ved tap'),
                              ([100,100,106,103],'Sikring av gevinst')]:
            with self.subTest(cause=cause):
                s = main.fresh()
                for n, price in enumerate(prices):
                    markets.install(s,{'EURUSD':quote(15+n,price)})
                    main.tick(s,LIVE,T+86400*n,.007)
                self.assertEqual(s['exitReason']['EURUSD'],cause)
                self.assertEqual(s['count'],1)
                self.assertIn('EURUSD',s['shadow']['pos'])
                s = json.loads(json.dumps(s))
                main.tick(s,LIVE,T+86400*n+60,.007)
                self.assertEqual(s['count'],1)
                markets.install(s,{'EURUSD':quote(16+n,99)})
                main.tick(s,LIVE,T+86400*(n+1),.007)
                self.assertEqual(s['count'],2)
                self.assertEqual(s['log'][0][-1],cause)
                self.assertAlmostEqual(s['log'][0][3],1500/1.001*.99)
                self.assertFalse(s['shadow']['pos'])

    def test_domestic_feed_survives_currency_outage(self):
        class End(BaseException): pass
        def wait(seconds):
            if seconds>3: raise End()
        state = main.fresh()
        series = trend(datetime.fromtimestamp(T,markets.OSLO).date())
        with patch.object(markets,'currencies',side_effect=TimeoutError), \
             patch.object(markets,'stock',return_value=series) as fetch:
            with self.assertRaises(End):
                markets.daily_worker(Ready(),lambda:state,lambda fn:fn(state),
                                     lambda:False,'test',wait,lambda:T,lambda fx:None)
        self.assertEqual(set(state['book']),set(markets.NO+['OBXD']))
        self.assertEqual(fetch.call_count,len(state['book']))
        self.assertIn('NVDA',state['stockErrors'])
        self.assertNotIn('NVDA',state['requested'])
        self.assertEqual(set(state['fxErrors']),set(markets.FX))
