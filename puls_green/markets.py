"""Small daily feeds. No broker connection. Only derived observations reach the simulator."""
import csv
import json
import math
import urllib.request
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode
from zoneinfo import ZoneInfo
from strategy import assess

CORE = ['BTC', 'ETH', 'SOL']
CRYPTO = CORE + ['XRP','ADA','LINK','AVAX']
FX = ['USDNOK','EURNOK','EURUSD','GBPUSD']
US = ['NVDA','TSLA','AAPL','MSFT','AMZN']
NO = ['EQNR','DNB','KOG','AKRBP']
ETF = ['QQQ','SPY','DAX','OBXD','GLD','SLV','USO']
EQUITY = US + NO + ETF
DAILY = FX + EQUITY
ALL = CRYPTO + DAILY
OSLO = ZoneInfo('Europe/Oslo')
NAMES = dict(zip(ALL, [
    'Bitcoin','Ethereum','Solana','XRP','Cardano','Chainlink','Avalanche',
    'USD/NOK','EUR/NOK','EUR/USD','GBP/USD',
    'Nvidia','Tesla','Apple','Microsoft','Amazon','Equinor','DNB','Kongsberg Gruppen','Aker BP',
    'Nasdaq-100 · ETF','S&P 500 · ETF','DAX · ETF','OBX · ETF','Gull · fond','Sølv · fond','Olje · futuresfond']))
GROUP = {k: ('Krypto' if k in CRYPTO else 'Valuta' if k in FX else
             'Aksjer' if k in US+NO else 'Indeks' if k in ETF[:4] else 'Råvarer') for k in ALL}


def cost(k, crypto_fee):
    return crypto_fee if k in CRYPTO else .001 if k in FX else .0025


def rank(prices, friction):
    if len(prices)<24:
        return 0
    x=prices[-24:]
    move=abs(x[-1]-x[0])
    distance=sum(abs(a-b) for a,b in zip(x,x[1:]))
    edge=max(0,move/x[0]-friction)
    return round(100*move/max(distance,1e-12)*edge/(edge+.01))


def currencies():
    url='https://data.norges-bank.no/api/data/EXR/B.USD+EUR+GBP.NOK.SP?format=csv&lastNObservations=120'
    with urllib.request.urlopen(url, timeout=12) as response:
        rows=csv.DictReader(response.read(300000).decode('utf-8-sig').splitlines(),delimiter=';')
        data={k:{} for k in ('USD','EUR','GBP')}
        for r in rows:
            v=float(r['OBS_VALUE'])
            if not 0<v<1000 or r['QUOTE_CUR']!='NOK' or r['UNIT_MULT']!='0':
                raise ValueError()
            data[r['BASE_CUR']][date.fromisoformat(r['TIME_PERIOD']).isoformat()]=v
    usd=data['USD']
    return dict(USDNOK=usd,EURNOK=data['EUR'],
                **{k+'USD':{d:p/usd[d] for d,p in data[k].items() if d in usd} for k in ('EUR','GBP')})


class LocalOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None


def stock(k, token, today, usd):
    domestic=k in NO+['OBXD']
    ticker=k+('.OL' if domestic else '.US')
    query=urlencode({'api_token':token, 'fmt':'json','from':str(today-timedelta(days=100)),
                     'to':str(today-timedelta(days=1))})
    with urllib.request.build_opener(LocalOnly()).open(
            'https://eodhd.com/api/eod/'+ticker+'?'+query,timeout=10) as r:
        rows=json.loads(r.read(150000))
    data={}
    for row in rows:
        d=date.fromisoformat(row['date'])
        if d>=today:
            continue
        rate=1
        if not domestic:
            stamp=max((day for day in usd if day<=str(d)),default=None)
            if not stamp or (d-date.fromisoformat(stamp)).days>5:
                continue
            rate=usd[stamp]
        v=float(row['adjusted_close'])*rate
        if not math.isfinite(v) or not 0<v<1e10:
            raise ValueError()
        data[str(d)]=v
    return data


def observation(k,series,t,previous=None):
    days=sorted(series)
    today=datetime.fromtimestamp(t,OSLO).date()
    if len(days)<24 or not 0<=(today-date.fromisoformat(days[-1])).days<=5:
        raise ValueError()
    prices=[series[d] for d in days[-24:]]
    if not all(0<x<1e10 for x in prices):
        raise ValueError()
    friction=2*cost(k,0)
    regime,side,weight=assess(prices,friction)
    old=previous.get('date') if previous else None
    return dict(date=days[-1], mid=prices[-1], regime=regime, side=side, weight=weight,
                prices=prices, adjustments={d:series[d] for d in (previous or {}).get('dates',[]) if d in series},
                score=rank(prices,friction), prior=series.get(old), prior_date=old)


def install(s, batch):
    book=s.setdefault('book',{})
    for k,row in batch.items():
        if k not in book or row['date']>book[k]['date']:
            book[k]=row


def due(now):
    """Fetch completed sessions Tue–Sat UTC. On first install also fetch over the weekend."""
    return now.hour>=5 and now.weekday() in (1,2,3,4,5)


def daily_worker(ready, get_state, update, reduced, token, wait, clock, publish_fx):
    from strategy import fx_test
    ready.wait()
    while True:
        try:
            s=get_state()
            now=datetime.fromtimestamp(clock(),timezone.utc)
            old={k:{'date':d} for k,d in s.get('seen',{}).items()}
            for k,d in s.get('shadow',{}).get('seen',{}).items():
                old.setdefault(k,{'date':d})['dates']=[d]
            try:
                rates=currencies()
            except Exception as exc:
                print('Valutakurser',type(exc).__name__)
                rates={}
            batch={}
            errors={}
            for k in FX:
                try:
                    batch[k]=observation(k,rates[k],clock(),old.get(k))
                except Exception:
                    errors[k]='Mangler fersk dagskurs'
            def update_fx(x):
                install(x,batch)
                x['fxErrors']=errors.copy()
            update(update_fx)
            fx_failed=bool(errors)
            errors={}
            if not reduced():
                results_fx={}
                for code in ('USD','EUR'):
                    series=rates.get(code+'NOK',{})
                    if len(series)>=26:
                        try:
                            results_fx[code]=fx_test(series)
                        except Exception as exc:
                            print('Valutatest',type(exc).__name__)
                publish_fx(results_fx)
            if token and (due(now) or not s.get('stockDay')) and s.get('stockDay')!=str(now.date()):
                # Reserve each call before I/O, including unsuccessful requests and restarts.
                results={}
                held=set(get_state()['pos']) | set(get_state().get('shadow',{}).get('pos',{}))
                for k in sorted(EQUITY,key=lambda j:j not in held):
                    if reduced() and k not in held:
                        continue
                    if get_state().get('requested',{}).get(k)==str(now.date()):
                        continue
                    if k not in NO+['OBXD'] and 'USDNOK' not in batch:
                        errors[k]='Venter på USD/NOK'
                        continue
                    update(lambda x:x.setdefault('requested',{}).update({k:str(now.date())}))
                    try:
                        data=stock(k,token,now.date(),rates.get('USDNOK',{}))
                        results[k]=observation(k,data,clock(),old.get(k))
                    except Exception:
                        errors[k]='Sjekk nøkkel, dekning eller kurs'
                    wait(3)
                def finish(x):
                    install(x,results)
                    if all(x.get('requested',{}).get(k)==str(now.date()) for k in EQUITY):
                        x['stockDay']=str(now.date())
                    failures=x.setdefault('stockErrors',{})
                    for k in results:
                        failures.pop(k,None)
                    failures.update(errors)
                update(finish)

            wait(900 if fx_failed else 3600)
        except Exception as exc:
            print('Dagskurser',type(exc).__name__)
            try:
                update(lambda x:x.update(fxErrors={k:'Kursfeil' for k in FX}))
            except Exception:
                pass
            wait(900)
