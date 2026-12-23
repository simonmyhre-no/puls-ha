import json,time,math,threading,urllib.request,statistics
from datetime import datetime
from migration import LIMIT, unpack, validate
import tarfile
from health import monitor
from puls_sync import Export
export=Export({})
from strategy import assess, select, scale, alternatives, quote_guard
from copy import deepcopy
from datetime import date, timedelta
from markets import CORE, CRYPTO, DAILY, EQUITY, FX, ALL, OSLO, NO, NAMES, GROUP, cost, rank, daily_worker
fx={}
def publish_fx(data):
    global fx
    fx=data

from email.utils import parsedate_to_datetime
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from zoneinfo import ZoneInfo

COINS=CORE
FILE=Path('/data/puls.json')
lock=threading.Lock()
error='Venter på første kurs'
def fresh():
    return dict(cash=5000,pos={},fees=0,log=[],hist=[],samples=[],base={},peak=5000,
                dd=0,day='',halt=False,daily=False,paused=False,price={},ts=0,
                total=5000,bench=5000,signals={},cool={},count=0,start=0)

def quotes():
    with urllib.request.urlopen(urllib.request.Request('https://api.firi.com/v2/markets/tickers',headers={'User-Agent':'Puls/1.6 HomeAssistant','Accept':'application/json'}),timeout=15) as r:
        if abs(time.time()-parsedate_to_datetime(r.headers['Date']).timestamp())>180:
            raise ValueError('Gammelt kurssvar')
        rows={x['market']:x for x in json.load(r)}
    out={}
    for k in CRYPTO:
        try:
            a,b=[float(rows[k+'NOK'][field]) for field in ('bid','ask')]
            if 0<a<=b<1e10:
                out[k]=[a,b]
        except (KeyError,ValueError,TypeError):
            continue
    return out


def next_day(k,t):
    local=datetime.fromtimestamp(t,OSLO)
    # Allow for the fixing before publication and shortened exchange sessions.
    cutoff=14 if k in FX else 13 if k in NO+['OBXD'] else 18
    return str(local.date()+timedelta(days=int(local.hour>=cutoff)))


def set_pause(s, pause, at=None):
    if 'shadow' in s: set_pause(s['shadow'],pause,at)
    s['paused']=pause
    if pause:
        s['exitNext']=list(s['pos'])
        if at is not None:
            for k in s['pos']:
                if k in DAILY:
                    s.setdefault('exitAfter',{}).setdefault(k,next_day(k,at))
        s['orders']={}
        for k in s['pos']:
            s.setdefault('exitReason',{}).setdefault(k,'Pause eller tapsgrense')


def tick(s,live,t,f,reduced=False,stock_enabled=False):
    if not s['base'] and not all(k in live for k in CORE):
        return
    if 'shadow' not in s:
        ref=deepcopy({k:v for k,v in s.items() if k not in ('hist','log','radar','book')})
        ref.update(hist=[],log=[])
        s['shadow']=ref
        s['comparison']=dict(start=t,base=s['total'],fees=s['fees'],count=s['count'],
                             day='',up=0,activeUp=0,trendUp=0,elapsed=0)
    s['comparison'].setdefault('guardSince',t)
    ref=s['shadow']
    for key in ('book','fxErrors','stockErrors'):
        ref[key]=s.get(key,{})
    ref['paused']=s['paused']
    for portfolio,active in ((ref,False),(s,True)):
        run_portfolio(portfolio,live,t,f,reduced,stock_enabled,active)
    for key in ('book','radar','fxErrors','stockErrors'):
        ref.pop(key,None)
    ref.update(hist=[],log=[])
    compare(s,ref,t)


def compare(s,ref,t):
    c=s['comparison']
    dt=max(0,min(t-c.get('last',t),120))
    c['last']=t
    c['elapsed']+=dt
    if c['day']!=s['day']:
        if c['day'] and c.get('full') and c['benchmark']>0 and s['bench']>c['benchmark']:
            c['up']+=s['bench']/c['benchmark']-1
            for key in ('active','trend'):
                c[key+'Up']+=(s if key=='active' else ref)['total']/max(1,c[key+'Open'])-1
        c.update(full=bool(c['day']),day=s['day'],benchmark=s['bench'],
                 activeOpen=s['total'],trendOpen=ref['total'])
    for key,p in (('active',s),('trend',ref)):
        prev=c.get(key,{})
        used=1-p['cash']/p['total'] if p['total']>0 else 0
        area=prev.get('area',0)+dt*prev.get('used',0)
        peak=max(prev.get('peak',c['base']),p['total'])
        c[key]=dict(total=p['total'],fees=p['fees']-c['fees'],count=p['count']-c['count'],
                    used=used,area=area,average=area/c['elapsed'] if c['elapsed'] else used,
                    peak=peak,dd=max(prev.get('dd',0),1-p['total']/peak),
                    capture=c[key+'Up']/c['up'] if c['up'] else None)


def track_positions(s,fresh,t):
    """Local chart cache only. Store price relative to entry across split adjustments."""
    old=s.get('tracking',{})
    tracking={}
    for k,x in s['pos'].items():
        if k in old:
            item=old[k]
        else:
            last=next((r for r in s['log'] if r[1]==k),None)
            opened=last[0] if last and last[2]==('Åpne short' if x.get('short') else 'Kjøp') else None
            item=dict(opened=opened,points=[],step=300)
        tracking[k]=item
        if k not in fresh:
            continue
        points=item['points']
        item['at']=t
        if not points or t-points[-1][0]>=item['step']:
            ratio=s['price'][k][int(x.get('short',False))]/x['entry']
            points.append([t,ratio])
            if len(points)>96:
                item['points']=points[::2]
                item['step']*=2
    s['tracking']=tracking

def run_portfolio(s,live,t,f,reduced,stock_enabled,active):
    day=datetime.fromtimestamp(t,OSLO).date().isoformat()
    if day!=s['day']:
        s.update(day=day,daily=False,opening=s['total'])
    if not s['base']:
        if not all(k in live for k in CORE):
            return
        s.update(start=t,base={k:5000/3/(1+f)/live[k][1] for k in CORE})
    sides=s.setdefault('sides',[])
    if t-s['ts']>180:
        s['samples']=[]
        sides.clear()
    p=dict(s['price'])
    p.update(live)
    if live:
        s['ts']=t
    s.update(price=p,bench=sum(s['base'][k]*p[k][0] for k in CORE),fee=f)
    samples=s['samples']
    sampled=bool(live) and (not samples or t-samples[-1][0]>=295)
    if sampled:
        sides.append([t,{k:list(v) for k,v in live.items()}])
        del sides[:-24]
        samples.append([t,{k:sum(v)/2 for k,v in live.items()}])
        del samples[:-24]
    pos=s['pos']
    book=s.get('book',{})
    seen=s.setdefault('seen',{})
    orders=s.setdefault('orders',{})
    exits=set(s.get('exitNext',[]))
    reasons=s.get('exitReason',{})
    fresh=set(live)
    after=s.setdefault('exitAfter',{})
    for k,row in book.items():
        if seen.get(k,'')>=row['date'] or (date.fromisoformat(day)-date.fromisoformat(row['date'])).days>5:
            continue
        if k in pos and k in EQUITY and k in p:
            # Rebase old units for splits/dividends, preserving the original NOK exposure.
            prior=row.get('adjustments',{}).get(seen.get(k)) if seen.get(k) else None
            if row['prior_date']==seen.get(k): prior=row['prior']
            if not prior:
                continue
            factor=prior/p[k][0]
            pos[k]['entry']*=factor
            pos[k]['qty']/=factor
        p[k]=[row['mid'],row['mid']]
        seen[k]=row['date']
        if row['date']>=after.get(k,''):
            fresh.add(k)

    def value(k):
        x=pos[k]
        return x['qty']*(2*x['entry']-p[k][1] if x.get('short') else p[k][0])
    def mark():
        v=s['cash']+sum(value(k) for k in pos)
        s.update(total=v,peak=max(s['peak'],v))
        s['dd']=max(s['dd'],1-v/s['peak'])
        if v<=3750: s['halt']=True
        if v<=s['opening']*.95: s['daily']=True
    def record(k,side,amount,fee,why):
        s['fees']+=fee
        s['count']+=1
        s['log'].insert(0,[t,k,side,amount,fee,why])
        del s['log'][100:]
    stats=s.setdefault('results',{})
    def sell(k,why):
        collateral=value(k)
        x=pos.pop(k)
        short=x.get('short',False)
        amount=x['qty']*p[k][int(short)]
        charge=amount*cost(k,f)
        if active and x.get('budget'):
            recent=stats.setdefault(x['model'],[])
            recent.append((collateral-charge)/x['budget']-1)
            del recent[:-20]
        s['cash']+=collateral-charge
        s['cool'][k]=t+3600
        record(k,'Dekk short' if short else 'Salg',amount,charge,why)
        mark()
    def blocked(): return s['halt'] or s['daily'] or s['paused']
    mark()
    s['market']={}
    s['signals']={}
    radar={}
    candidates=[]
    for k in ALL:
        daily=k in DAILY
        row=book.get(k,{})
        reason='Avventer'
        model='Trend'
        score=typical=None
        pairs=[]
        side=w=0
        enabled=not reduced or k in CORE
        if daily:
            enabled=enabled and (k in FX or stock_enabled)
            regime=row.get('regime','Venter')
            score=row.get('score')
            if k in EQUITY and not stock_enabled:
                reason='Krever EODHD-nøkkel'
            elif k in s.get('fxErrors',{}) or k in s.get('stockErrors',{}):
                reason='Kursfeil'
            elif not row:
                reason='Venter på dagskurs'
            elif seen.get(k)!=row['date']:
                reason='Mangler justeringskurs'
            elif (date.fromisoformat(day)-date.fromisoformat(row['date'])).days>5:
                reason='Gammel dagskurs'
            elif k not in fresh:
                reason='Venter på neste kurs' if k in orders else 'Avventer'
            else:
                previous=orders.pop(k,None)
                # Never fill on a close already published when we made the decision.
                if previous and row['date']>=previous['earliest'] and (date.fromisoformat(row['date'])-date.fromisoformat(previous['date'])).days<=5:
                    side,w,priority=previous['side'],previous['weight'],previous['score']
                    model=previous.get('model','Trend')
                choice,direction,size='Trend',row['side'],row['weight']
                if active and not reduced:
                    choice,direction,size,_=select(row.get('prices',[]),2*cost(k,f),regime,direction,size,stats)
                if size and enabled and not blocked() and k not in pos:
                    earliest=next_day(k,t)
                    orders[k]=dict(side=direction,weight=size,score=score,model=choice,
                                   date=row['date'],earliest=str(earliest))
                    reason='Venter på neste kurs'
        else:
            series=[]
            for _,points in reversed(samples):
                if k not in points: break
                series.append(points[k])
            series.reverse()
            if k in live:
                bid,ask=p[k]
                gap=1-bid/ask
                regime,side,w=assess(series,gap+2*f,1-s['total']/s['peak'])
                score=priority=rank(series,gap+2*f)
                if active and not reduced and k not in pos:
                    model,side,w,_=select(series,gap+2*f,regime,side,w,stats)
                    if model!='Trend' and s['total']<=s['peak']*.9: w*=.5
                for _,points in reversed(sides):
                    if k not in points: break
                    pairs.append(points[k])
                pairs.reverse()
                typical,warning=quote_guard(pairs,model,side)
                if gap>=(.02 if side<0 else .035):
                    reason='Stor spread'
                    w=0
                elif warning and (w or typical is None or not side):
                    reason=warning
                    w=0
                elif w and not sampled:
                    reason='Venter på ny femminutterskurs'
                    w=0
                elif side and not w:
                    reason='Svakt signal etter kostnader'
            else:
                regime='Uten kurs'
                reason='Ingen fersk kurs'
        owner=pos.get(k,{}).get('model',model)
        continuation=row.get('side') if daily else side
        if owner!='Trend' and k in fresh:
            prices=row.get('prices',[]) if daily else series
            _,hold=alternatives(prices,0)
            continuation=0 if regime=='Urolig' else hold.get(owner,0)
        if not enabled or (daily and (not row or (date.fromisoformat(day)-date.fromisoformat(row['date'])).days>5)):
            orders.pop(k,None)
            if reduced: reason='Redusert drift'
        if k in pos:
            x=pos[k]
            short=x.get('short',False)
            sign=-1 if short else 1
            reason='Short' if short else 'Lang'
            if k in fresh:
                profit=sign*(p[k][int(short)]/x['entry']-1)
                x['best']=max(profit,x.get('best',0))
                if k in exits:
                    sell(k,reasons.get(k,'Planlagt lukking'))
                else:
                    why=None
                    if blocked(): why='Pause eller tapsgrense'
                    elif profit<=(-.035 if short else -.05): why='Stopp ved tap'
                    elif x['best']>=.04 and profit<=x['best']-.02: why='Sikring av gevinst'
                    elif (daily or len(series)==24) and sign!=continuation:
                        why='Trend brutt' if owner=='Trend' else 'Signal utløpt'
                    if why:
                        if daily:
                            # A newly observed close cannot also fill its own exit signal.
                            exits.add(k)
                            reasons[k]=why
                        else:
                            sell(k,why)
                if k not in pos: reason='Lukket'
        elif t<s['cool'].get(k,0):
            reason='Hviletid'
            orders.pop(k,None)
        elif enabled and w and not blocked():
            if daily and s['total']<=s['peak']*.9: w*=.5
            factor=scale(stats,model) if active else 1
            w=min(.15 if side<0 else .30,w*factor)
            candidates.append((priority*factor,w,k,side,model,continuation))
        s['market'][k]=regime
        s['signals'][k]=reason
        radar[k]=dict(name=NAMES[k],group=GROUP[k],score=score,date=row.get('date'),
                      stale=(k not in live if not daily else not row or
                             (date.fromisoformat(day)-date.fromisoformat(row['date'])).days>5
                             or seen.get(k)!=row['date'] or (k in EQUITY and not stock_enabled)
                             or k in s.get('fxErrors',{}) or k in s.get('stockErrors',{})),
                      fee=cost(k,f))
        if not daily:
            radar[k].update(typical=typical,quoteCount=len(pairs))
    risk_unknown=any(radar[k]['stale'] for k in pos)
    sizing_equity=s['total']
    for priority,w,k,direction,model,continuation in sorted(candidates,reverse=True):
        if blocked(): break
        if any(j in pos for j in exits):
            s['signals'][k]='Venter på planlagt lukking'
            continue
        if risk_unknown:
            s['signals'][k]='Venter på verdsetting'
            continue
        short=direction<0
        entry=p[k][0 if short else 1]
        locked=sum(x['qty']*x['entry'] for x in pos.values())
        budget=min(s['cash'],sizing_equity*w,sizing_equity*.90-locked)
        if budget<100:
            s['signals'][k]='Ikke ledig ramme'
            continue
        net=budget/(1+cost(k,f))
        pos[k]=dict(qty=net/entry,entry=entry,short=short)
        if active: pos[k].update(model=model,budget=budget)
        s['cash']-=budget
        orders.pop(k,None)
        record(k,'Åpne short' if short else 'Kjøp',budget,budget-net,
               ('Dagssignal' if k in DAILY else s['market'][k])+f' · {model} · ramme {w:.1%}')
        s['signals'][k]='Short' if short else 'Lang'
        if k in DAILY and continuation!=direction:
            exits.add(k)
            reasons[k]='Trend brutt' if model=='Trend' else 'Signal utløpt'
        mark()
    if blocked():
        orders.clear()
        for k in list(pos):
            if k in fresh and k not in DAILY:
                sell(k,'Pause eller tapsgrense')
            else:
                exits.add(k)
                reasons.setdefault(k,'Pause eller tapsgrense')
        s['signals']={k:'Pause' for k in ALL}
    s['exitNext']=sorted(exits.intersection(pos))
    s['exitReason']={k:reasons.get(k,'Planlagt lukking') for k in s['exitNext']}
    s['exitAfter']={k:after.get(k,next_day(k,t)) for k in s['exitNext'] if k in DAILY}
    for k in s['exitNext']: s['signals'][k]='Lukk ved neste kurs'
    if active: track_positions(s,fresh,t)
    s['radar']=radar
    s['values']={k:value(k) for k in pos}
    if fresh and (not s['hist'] or t-s['hist'][-1][0]>=895):
        s['hist'].append([t,s['total'],s['bench']])
        del s['hist'][:-2880]

def save(state):
    tmp=FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(state,allow_nan=False))
    tmp.replace(FILE)
def update(fn):
    global state
    with lock:
        new=json.loads(json.dumps(state))
        fn(new)
        save(new)
        state=new
ready=threading.Event()

def initialize(data):
    global state
    new=validate(unpack(data),fresh()) if data else fresh()
    with lock:
        if ready.is_set() or FILE.exists():
            raise FileExistsError()
        save(new)
        state=new
        ready.set()

def poll_interval(s, reduced):
    # Always check open positions and pending exits every minute.
    if not reduced or s['pos'] or s.get('shadow',{}).get('pos') or not s['samples']:
        return 60
    # Keep the five-minute sampling cadence (120 + 120 + 60).
    return 60 if s['ts']-s['samples'][-1][0] >= 235 else 120

def poll():
    global error
    ready.wait()
    while True:
        start=time.monotonic()
        try:
            p=quotes()
        except Exception as exc:
            print('Firi',type(exc).__name__)
            p={}
        try:
            update(lambda x:tick(x,p,int(time.time()),fee,monitor.reduced(),bool(stock_token)))
            error='' if all(k in p for k in CORE) else 'Mangler Firi-kurser. Siste kjente verdi brukes.'
        except Exception as e:
            print(type(e).__name__,str(e))
            error='Oppdatering feilet. Handel venter på nye kurser. Se apploggen.'
        export.record(state, monitor.report, fx, error)
        time.sleep(max(1,poll_interval(state,monitor.reduced())-(time.monotonic()-start)))

class Handler(BaseHTTPRequestHandler):
    def allowed(self):
        return self.client_address[0] in ('172.30.32.2','127.0.0.1')
    def reply(self,body,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if not self.allowed(): return self.send_error(403)
        if self.path=='/': return self.reply(Path('index.html').read_bytes(),'text/html')
        if self.path!='/state': return self.send_error(404)
        with lock:
            x=dict(state,sync=export.status.copy(),health=monitor.report,fx=fx,setup=not ready.is_set(),error=error,n=len(state['samples']))
            del x['samples']
            x.pop('sides',None)
            x.pop('shadow',None)
            x.pop('book',None)
        self.reply(json.dumps(x).encode(),'application/json')
    def do_POST(self):
        if not self.allowed() or self.headers.get('X-Puls')!='1': return self.send_error(403)
        if self.path in ('/import','/begin'):
            if ready.is_set(): return self.send_error(409)
            try:
                size=int(self.headers.get('Content-Length','0'))
                if self.path=='/import' and not 0<size<=LIMIT: return self.send_error(413)
                initialize(self.rfile.read(size) if self.path=='/import' else None)
            except FileExistsError: return self.send_error(409)
            except (ValueError,KeyError,TypeError,tarfile.TarError,OSError,EOFError,RecursionError):
                return self.send_error(400)
            return self.reply(b'{}','application/json')
        if not ready.is_set(): return self.send_error(409)
        if self.path not in ('/pause','/resume'): return self.send_error(404)
        update(lambda x:set_pause(x,self.path=='/pause',time.time()))
        self.reply(b'{}','application/json')
    def log_message(self,*args): pass

if __name__=='__main__':
    state=json.loads(FILE.read_text()) if FILE.exists() else fresh()
    if FILE.exists(): ready.set()
    options=json.loads(Path('/data/options.json').read_text())
    fee=float(options['fee_percent'])/100
    export=Export(options)
    stock_token=(options.get('eodhd_token') or '').strip()
    del options
    if export.api:
        threading.Thread(target=export.run,args=(ready,monitor.reduced),daemon=True).start()
    threading.Thread(target=monitor.run,daemon=True).start()
    threading.Thread(target=daily_worker,args=(ready,lambda:state,update,monitor.reduced,stock_token,time.sleep,time.time,publish_fx),daemon=True).start()
    threading.Thread(target=poll,daemon=True).start()
    ThreadingHTTPServer(('0.0.0.0',8099),Handler).serve_forever()
