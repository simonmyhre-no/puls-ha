import json,time,math,threading,urllib.request,statistics
from datetime import datetime
from migration import LIMIT, unpack, validate
import tarfile
from health import monitor
from puls_sync import Export
export=Export({})
from strategy import assess,fx_data
fx={}
def refresh_fx():
    global fx
    ready.wait()
    while True:
        try:
            if monitor.reduced():
                time.sleep(60)
                continue
            fx=fx_data()
            time.sleep(21600)
        except Exception as exc:
            print("Norges Bank",type(exc).__name__)
            time.sleep(1800)

from email.utils import parsedate_to_datetime
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from zoneinfo import ZoneInfo

COINS=['BTC','ETH','SOL']
FILE=Path('/data/puls.json')
lock=threading.Lock()
error='Venter på første kurs'
def fresh():
    return dict(cash=5000,pos={},fees=0,log=[],hist=[],samples=[],base={},peak=5000,
                dd=0,day='',halt=False,daily=False,paused=False,price={},ts=0,
                total=5000,bench=5000,signals={},cool={},count=0,start=0)

def quotes():
    with urllib.request.urlopen(urllib.request.Request('https://api.firi.com/v2/markets/tickers',headers={'User-Agent':'Puls/1.2 HomeAssistant','Accept':'application/json'}),timeout=15) as r:
        if abs(time.time()-parsedate_to_datetime(r.headers['Date']).timestamp())>180:
            raise ValueError('Gammelt kurssvar')
        rows={x['market']:x for x in json.load(r)}
    out={}
    for k in COINS:
        a,b=[float(rows[k+'NOK'][field]) for field in ('bid','ask')]
        if not 0<a<=b<1e10: raise ValueError('Ugyldig pris')
        out[k]=[a,b]
    return out

def tick(s,p,t,f):
    day=datetime.fromtimestamp(t,ZoneInfo('Europe/Oslo')).date().isoformat()
    if day!=s['day']:
        s.update(day=day,daily=False,opening=s['total'])
    if not s['base']:
        s.update(start=t,base={k:5000/3/(1+f)/p[k][1] for k in COINS})
    if t-s['ts']>180: s['samples']=[]
    s.update(price=p,ts=t,bench=sum(s['base'][k]*p[k][0] for k in COINS),fee=f)
    samples=s['samples']
    if not samples or t-samples[-1][0]>=295:
        samples.append([t,{k:sum(p[k])/2 for k in COINS}])
        del samples[:-24]
    pos=s['pos']
    def value(k):
        x=pos[k]
        if x.get('short'):
            return x['qty']*(2*x['entry']-p[k][1])
        return x['qty']*p[k][0]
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
    def sell(k,why):
        collateral=value(k)
        x=pos.pop(k)
        short=x.get('short',False)
        amount=x['qty']*p[k][int(short)]
        s['cash']+=collateral-amount*f
        s['cool'][k]=t+3600
        record(k,'Dekk short' if short else 'Salg',amount,amount*f,why)
        mark()
    def blocked(): return s['halt'] or s['daily'] or s['paused']
    mark()
    s['market']={}
    candidates=[]
    for k in COINS:
        bid,ask=p[k]
        gap=1-bid/ask
        regime,direction,w=assess([row[1][k] for row in samples],gap+2*f,1-s['total']/s['peak'])
        s['market'][k]=regime
        reason='Avventer'
        if k in pos:
            x=pos[k]
            short=x.get('short',False)
            sign=-1 if short else 1
            price=ask if short else bid
            profit=sign*(price/x['entry']-1)
            x['best']=max(profit,x.get('best',0))
            if profit<=(-.035 if short else -.05): sell(k,'Stopp ved tap')
            elif x['best']>=.04 and profit<=x['best']-.02: sell(k,'Sikring av gevinst')
            elif len(samples)==24 and sign!=direction: sell(k,'Trend brutt')
            else: reason='Short' if short else 'Lang'
        elif gap>=(.02 if direction<0 else .035): reason='Stor spread'
        elif t<s['cool'].get(k,0): reason='Hviletid'
        elif w and not blocked(): candidates.append((w,k,direction))
        elif direction: reason='Svakt signal etter kostnader'
        s['signals'][k]=reason
    sizing_equity=s["total"]
    for w,k,direction in sorted(candidates,reverse=True):
        if blocked(): break
        short=direction<0
        entry=p[k][0 if short else 1]
        locked=sum(x['qty']*x['entry'] for x in pos.values())
        budget=min(s['cash'],sizing_equity*w,sizing_equity*.90-locked)
        if budget<100: continue
        net=budget/(1+f)
        pos[k]=dict(qty=net/entry,entry=entry,short=short)
        s['cash']-=budget
        record(k,'Åpne short' if short else 'Kjøp',budget,budget-net,
               s['market'][k]+f' · ramme {w:.1%}')
        s['signals'][k]='Short' if short else 'Lang'
        mark()
    if blocked():
        for k in list(pos): sell(k,'Pause eller tapsgrense')
        s['signals']={k:'Pause' for k in COINS}
    s['values']={k:value(k) for k in pos}
    if not s['hist'] or t-s['hist'][-1][0]>=895:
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
    if not reduced or s['pos'] or not s['samples']:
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
            update(lambda x:tick(x,p,int(time.time()),fee))
            error=''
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
        update(lambda x:x.update(paused=self.path=='/pause'))
        self.reply(b'{}','application/json')
    def log_message(self,*args): pass

if __name__=='__main__':
    state=json.loads(FILE.read_text()) if FILE.exists() else fresh()
    if FILE.exists(): ready.set()
    options=json.loads(Path('/data/options.json').read_text())
    fee=float(options['fee_percent'])/100
    export=Export(options)
    del options
    if export.api:
        threading.Thread(target=export.run,args=(ready,monitor.reduced),daemon=True).start()
    threading.Thread(target=monitor.run,daemon=True).start()
    threading.Thread(target=refresh_fx,daemon=True).start()
    threading.Thread(target=poll,daemon=True).start()
    ThreadingHTTPServer(('0.0.0.0',8099),Handler).serve_forever()
