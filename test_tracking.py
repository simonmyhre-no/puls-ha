import unittest
from test_multi import simulate, MOM, main

class Tracking(unittest.TestCase):
    def test_live(self):
        s=simulate(MOM)
        self.assertEqual(s['tracking']['BTC']['opened'],s['log'][0][0])
        self.assertNotIn('tracking',s['shadow'])

    def test_history(self):
        s=dict(pos={'BTC':dict(entry=100,short=True)},price={'BTC':[95,96]},
               log=[[1,'BTC','Åpne short']])
        for i in range(500):
            main.track_positions(s,{'BTC'},1+i*300)
        track=s['tracking']['BTC']
        self.assertEqual(track['points'][0],[1,.96])
        self.assertLessEqual(len(track['points']),96)
        main.track_positions(s,set(),200000)
        self.assertEqual(track['at'],1+499*300)
        s['pos'].clear()
        main.track_positions(s,set(),200001)
        self.assertFalse(s['tracking'])
