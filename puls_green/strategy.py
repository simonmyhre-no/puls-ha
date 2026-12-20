"""Rules for paper trading. All weights refer to initial position sizes."""
import csv
from datetime import date
from statistics import fmean, pstdev
from urllib.request import urlopen

def assess(prices, cost, drawdown=0):
    if len(prices)<24:
        return 'Samler kurser',0,0
    x=prices[-24:]
    fast=fmean(x[-6:])/fmean(x)-1
    move=x[-1]/x[0]-1
    changes=[b/a-1 for a,b in zip(x,x[1:])]
    vol=pstdev(changes)
    efficiency=abs(move)/max(1e-10,sum(map(abs,changes)))
    if vol>.025 or abs(changes[-1])>.05:
        return 'Urolig',0,0
    direction=1 if fast>0 else -1
    if abs(fast)<max(.005,vol*1.5) or direction*move<=0 or efficiency<.35:
        return 'Sidelengs',0,0
    regime='Stigende' if direction==1 else 'Fallende'
    if abs(move)<=cost or (x[-1]/x[-4]-1)*direction<=0:
        return regime,direction,0
    strong=efficiency>.65 and abs(move)>max(2*cost,.022)
    size=(.30 if strong else .15) if direction==1 else (.15 if strong else .075)
    if vol>.006: size*=.5
    if drawdown>=.10: size*=.5
    return regime,direction,size

def fx_test(series):
    # Decide from prior observations, fill at the next published midpoint.
    dates=sorted(series)[-120:]
    if len(dates)<26: raise ValueError('For få valutakurser')
    x=[series[d] for d in dates]
    balance=1.0
    qty=entry=0
    trades=0
    for i in range(24,len(x)):
        _,direction,w=assess(x[i-24:i],.002)
        if qty and (qty*direction<=0 or i==len(x)-1):
            balance+=qty*(x[i]-entry)-abs(qty)*x[i]*.001
            qty=0
        if not qty and w and i<len(x)-1:
            entry=x[i]
            qty=direction*balance*w/entry
            balance-=abs(qty)*entry*.001
            trades+=1
    regime,side,w=assess(x,.002)
    return dict(start=dates[24],end=dates[-1],result=balance-1,hold=x[-1]/x[24]*.999/1.001-1,
                trades=trades,regime=regime,weight=side*w)

def fx_data():
    url='https://data.norges-bank.no/api/data/EXR/B.USD+EUR.NOK.SP?format=csv&lastNObservations=120'
    with urlopen(url,timeout=12) as response:
        rows=csv.DictReader(response.read(200000).decode('utf-8-sig').splitlines(),delimiter=';')
        data={'USD':{},'EUR':{}}
        for r in rows:
            v=float(r['OBS_VALUE'])
            if not 0<v<1000 or r['QUOTE_CUR']!='NOK' or r['UNIT_MULT']!='0': raise ValueError()
            data[r['BASE_CUR']][date.fromisoformat(r['TIME_PERIOD']).isoformat()]=v
    return {k:fx_test(v) for k,v in data.items()}
