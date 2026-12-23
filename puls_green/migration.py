"""Read a bounded Puls-only backup, without extracting files to disk."""
import io
import json
import math
import re
import tarfile
import time

LIMIT = 8 * 1024 * 1024
from markets import ALL, CORE, CRYPTO, DAILY, EQUITY
COINS=set(ALL)

def require(ok):
    if not ok:
        raise ValueError('Ugyldig Puls-fil')

def unpack(data, depth=0):
    if data.lstrip().startswith(b'{'):
        require(len(data) <= 1024*1024)
        return json.loads(data)
    require(depth < 2)
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:*') as archive:
        for i, item in enumerate(archive):
            require(i < 256 and item.offset_data + item.size <= 32*1024*1024)
            name = item.name.split('/')[-1]
            if item.isfile() and (name == 'puls.json' or re.fullmatch(r'local_puls_green\.tar(\.gz)?',name)):
                require(0 < item.size <= LIMIT)
                return unpack(archive.extractfile(item).read(), depth+1)
    raise ValueError('Mangler Puls-data')

def validate(s, template):
    def num(v):
        require(type(v) in (float,int) and 0<=v<1e16 and math.isfinite(v))
    def numbers(values):
        for v in values: num(v)
    s.pop('market',None)
    s.pop('values',None)
    # Discard cached data and pending entries on restore. Rebuild labels from trusted feeds.
    for key in ('tracking','sides','exitReason','shadow','comparison','results','radar','orders','stockErrors','fxErrors','stockDay','requested'):
        s.pop(key,None)
    from datetime import date
    require(isinstance(s.get('seen',{}),dict) and isinstance(s.get('exitAfter',{}),dict))
    for k,d in list(s.get('seen',{}).items())+list(s.get('exitAfter',{}).items()):
        require(k in DAILY and date.fromisoformat(d).isoformat()==d)
    for k in s.get('exitNext',[]): require(k in s['pos'])
    s.pop('book',None)
    require(set(template)<=set(s)<=set(template)|{'opening','fee','exitNext','seen','exitAfter'})
    for k,v in template.items():
        if type(v) is int: num(s[k])
        else: require(type(s[k]) is type(v))
    require(0<s['start']<=s['ts']<=time.time()+180 and s['peak']>=5000)
    require(re.fullmatch(r'\d{4}-\d{2}-\d{2}',s['day']))
    numbers([s['opening'],s['fee']])
    require(s['fee']<=.05 and type(s['count']) is int)
    require(set(s['base'])==set(CORE))
    require(set(CORE)<=set(s['price'])<=COINS and set(s['signals'])<=COINS)
    require(set(s['pos'])<=set(s['price']))
    for k in s['pos']:
        if k in DAILY: require(k in s.get('seen',{}))
    for k in ['pos','cool']: require(set(s[k])<=COINS)
    numbers(s['base'].values())
    numbers(s['cool'].values())
    for x in s['pos'].values():
        require({'qty','entry'}<=set(x)<={'qty','entry','short','best','model','budget'})
        if 'model' in x or 'budget' in x:
            require(x.get('model') in ('Trend','Rekyl','Utbrudd','Momentum'))
            num(x['budget'])
            require(x['budget']>0)
        require(type(x.get('short',False)) is bool and x['entry']>0)
        numbers([x['qty'],x['entry'],x.get('best',0)])
    for bid,ask in s['price'].values():
        numbers([bid,ask])
        require(0<bid<=ask)
    require(len(s['samples'])<=24 and len(s['hist'])<=2880 and len(s['log'])<=100)
    for t,p in s['samples']:
        num(t)
        require(bool(p) and set(p)<=set(CRYPTO))
        numbers(p.values())
        require(min(p.values())>0)
    for t,a,b in s['hist']: numbers([t,a,b])
    for t,k,action,n,f,why in s['log']:
        numbers([t,n,f])
        require(k in COINS and action in ('Kjøp','Salg','Åpne short','Dekk short') and re.fullmatch(r'[ a-zA-ZæøåÆØÅ0-9.%·]{1,64}',why))
    s['signals']={k:'Venter på kurs' for k in COINS}
    return s
