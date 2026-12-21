"""Rules for paper trading. All weights refer to initial position sizes."""
from statistics import fmean, median, pstdev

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



def alternatives(prices, friction):
    """Return eligible setups and independent holding directions."""
    if len(prices)<24:
        return {}, {}
    x=prices[-24:]
    last=x[-1]
    center=fmean(x[:-3])
    step=last/x[-2]-1
    impulse=last/x[-5]-1
    mean_side=(last<center)-(last>center)
    hold={'Rekyl':mean_side,
          'Utbrudd':(last>fmean(x[-8:]))-(last<fmean(x[-8:])),
          'Momentum':(last>x[-4])-(last<x[-4])}
    choices={}
    # Require room back to the mean and a first reversal.
    if mean_side*step>.001 and abs(center/last-1)>max(.01,1.5*friction,1.5*pstdev(x[:-3])/center):
        choices['Rekyl']=mean_side
    direction=1 if impulse>0 else -1
    boundary=max(x[:-1]) if direction>0 else min(x[:-1])
    if direction*(last/boundary-1)>.002 and abs(impulse)>max(.012,1.5*friction):
        choices['Utbrudd']=direction
    if abs(impulse)>max(.008,1.25*friction) and all(direction*(b-a)>0 for a,b in zip(x[-5:],x[-4:])):
        choices['Momentum']=direction
    return choices,hold


def scale(stats,name):
    recent=stats.get(name,[])
    if len(recent)<10:
        return 1
    return max(.75,min(1.25,1+10*fmean(recent)))


def select(prices,friction,regime,side,weight,stats):
    choices,hold=alternatives(prices,friction)
    if regime=='Urolig' or not choices:
        return 'Trend',side,weight,hold
    # Preserve established trends, rank supplementary setups by realised results.
    if weight:
        choices={'Trend':side,**choices}
    name=max(choices,key=lambda key:scale(stats,key))
    if name=='Trend':
        return name,side,weight,hold
    direction=choices[name]
    size=.10 if direction>0 else .05
    if pstdev(b/a-1 for a,b in zip(prices,prices[1:]))>.006:
        size*=.5
    return name,direction,size,hold


def quote_guard(pairs, model, side):
    """Check the bid and ask independently, using only completed observations."""
    if len(pairs) != 24:
        return None, 'Samler kjøps- og salgskurser'
    typical = median(1 - bid / ask for bid, ask in pairs)
    if typical >= (.02 if side < 0 else .035):
        return typical, 'Vanligvis stor spread'
    if side:
        intervals = {'Trend': 3, 'Rekyl': 1, 'Utbrudd': 4, 'Momentum': 4}[model]
        before, now = pairs[-1-intervals], pairs[-1]
        if any(side * (b - a) <= 0 for a, b in zip(before, now)):
            return typical, 'Bud og tilbud bekrefter ikke retningen'
    return typical, None
