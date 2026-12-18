# Erzeugt barf.ics aus bestand.csv, plan.csv, futter.csv und stand.txt. Aufruf im Repo-Ordner: python3 -I barf.py
import csv, datetime as dt, math, re, sys, os
from zoneinfo import ZoneInfo
HEUTE=dt.datetime.now(ZoneInfo('Europe/Berlin')).date()
STAND=dt.date.fromisoformat(open('stand.txt',encoding='utf-8').read().strip()); HORIZONT=STAND+dt.timedelta(100); ZYKLUS=21
WD={'Mo':0,'Di':1,'Mi':2,'Do':3,'Fr':4,'Sa':5,'So':6}; TAG=['Mo','Di','Mi','Do','Fr','Sa','So']
f=lambda d:f"{TAG[d.weekday()]} {d.strftime('%d.%m.')}"
plan={}
for r in csv.DictReader(open('plan.csv',encoding='utf-8'),delimiter=';'):
    plan.setdefault(WD[r['wochentag']],{})[r['zutat']]=int(r['gramm'])
# Futtermenge: plan.csv gilt für 700 g pro BARF-Tag, futter.csv (ab;gramm) sagt, ab wann welche Menge gilt
BASIS=700
FUT=sorted((dt.date.fromisoformat(r['ab']),int(r['gramm'])) for r in csv.DictReader(open('futter.csv',encoding='utf-8'),delimiter=';'))
# puffer.txt: so viele Gramm pro BARF-Tag rechnet der Kalender zusätzlich zur Rechner-Menge (Sicherheitsreserve, Ariane 13.12.2026)
PUFFER=int(open('puffer.txt',encoding='utf-8').read().strip()) if os.path.exists('puffer.txt') else 0
def gramm_am(d):
    g=FUT[0][1]
    for a,v in FUT:
        if a<=d: g=v
    return g
best=list(csv.DictReader(open('bestand.csv',encoding='utf-8'),delimiter=';'))
OFFEN={"Lehner's":{1,2,3,4}}
ZU={"Lehner's":[(dt.date(2026,12,24),dt.date(2027,1,10))]}
def offen(h,d): return (h not in OFFEN or d.weekday() in OFFEN[h]) and not any(a<=d<=b for a,b in ZU.get(h,[]))
day=lambda d,z,p=0: round(plan.get(d.weekday(),{}).get(z,0)*(gramm_am(d)+p)/BASIS)  # p: Puffer nur für Bestellmengen
def bedarf(z,a,b,p=0):
    s=0;d=a
    while d<=b: s+=day(d,z,p); d+=dt.timedelta(1)
    return s
events=[]
for h in dict.fromkeys(b['haendler'] for b in best):
    items=[b for b in best if b['haendler']==h]
    stock={b['zutat']:int(b['bestand_g']) for b in items}; pack={b['zutat']:int(b['packung_g']) for b in items}
    t=STAND  # stock gilt am Ende von t
    n=0
    while True:
        # Fehltage simulieren
        s=dict(stock); leer={}; d=t+dt.timedelta(1)
        while len(leer)<len(s):
            for z in s:
                if z in leer: continue
                if s[z]<day(d,z): leer[z]=d
                else: s[z]-=day(d,z)
            d+=dt.timedelta(1)
        erst=min(leer.values())
        if erst-dt.timedelta(7)>HORIZONT: break
        abhol=erst-dt.timedelta(1)
        while not offen(h,abhol): abhol-=dt.timedelta(1)
        ende=erst+dt.timedelta(ZYKLUS-1); urlaub=None
        for a,b in ZU.get(h,[]):
            if a<=ende+dt.timedelta(1) and b>=erst:
                x=b+dt.timedelta(1)
                while not offen(h,x): x+=dt.timedelta(1)
                if x>ende: ende=x; urlaub=(a,b,x)
        vor={z:max(0,stock[z]-bedarf(z,t+dt.timedelta(1),erst-dt.timedelta(1))) for z in stock}
        menge={}
        for z in stock:
            need=bedarf(z,erst,ende,PUFFER)-vor[z]
            menge[z]=0 if need<=0 else math.ceil(need/pack[z])*pack[z]
        events.append(dict(h=h,datum=erst-dt.timedelta(7),erst=erst,abhol=abhol,ende=ende,urlaub=urlaub,menge=menge,leer=leer,vorschau=n>0))
        # Kauf einbuchen: Bestand am Ende von erst-1 plus Kauf
        stock={z:vor[z]+menge[z] for z in stock}; t=erst-dt.timedelta(1); n+=1
# --erledigt "<Händler>" JJJJ-MM-TT: vorgeschlagene Menge der fälligen Fahrt als gekauft buchen,
# Bestand aller Zutaten auf das Ende dieses Tages umrechnen, bestand.csv und stand.txt schreiben, Kalender neu erzeugen
# optional dahinter tatsächlich gekaufte Mengen: "Zutat=Gramm" (fehlende Zutaten: 0 g gekauft)
if len(sys.argv)>=4 and sys.argv[1]=='--erledigt':
    hd,D=sys.argv[2],dt.date.fromisoformat(sys.argv[3])
    ev=next(e for e in events if e['h']==hd and not e['vorschau'])
    if len(sys.argv)>4:
        ev['menge']={b['zutat']:0 for b in best if b['haendler']==hd}
        for a in sys.argv[4:]:
            z,g=a.rsplit('=',1); assert z in ev['menge'], z; ev['menge'][z]=int(g)
    for b in best:
        g=int(b['bestand_g']); d=STAND+dt.timedelta(1)
        while d<=D: g=max(0,g-day(d,b['zutat'])); d+=dt.timedelta(1)
        if b['haendler']==hd: g+=ev['menge'][b['zutat']]
        b['bestand_g']=str(g)
    with open('bestand.csv','w',encoding='utf-8',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=list(best[0].keys()),delimiter=';',lineterminator='\n'); w.writeheader(); w.writerows(best)
    with open('stand.txt','w',encoding='utf-8') as fh: fh.write(D.isoformat()+'\n')
    sys.stdout.flush()
    os.execv(sys.executable,[sys.executable,'-I',sys.argv[0]])
for e in events:
    print(e['h'],'Erinnerung',f(e['datum']),'abholen',f(e['abhol']),'reicht bis',f(e['ende']),{k:v for k,v in e['menge'].items() if v})
def fold(line):
    b=line.encode('utf-8'); out=[]
    while len(b)>75:
        cut=75 if not out else 74
        while (b[cut]&0xC0)==0x80: cut-=1
        out.append(b[:cut]); b=b[cut:]
    out.append(b); return b'\r\n '.join(out).decode('utf-8')
esc=lambda s:s.replace('\\','\\\\').replace(';','\\;').replace(',','\\,').replace('\n','\\n')
slug=lambda s:re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
kg=lambda g:f"{g/1000:.1f}".replace('.',',')+" kg"
L=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//barf//bestellung//DE','CALSCALE:GREGORIAN','X-WR-CALNAME:BARF','X-WR-TIMEZONE:Europe/Berlin']
now=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
for e in events:
    h=e['h']
    teile=[f"Alles für {f(e['erst'])} bis einschl. {f(e['ende'])}."]
    if h in OFFEN: teile.append(f"Abholen spätestens {f(e['abhol'])} (Lehner's: Di–Fr vormittags).")
    else: teile.append(f"Spätestens {f(e['abhol'])} holen.")
    if e['urlaub']:
        a,b,x=e['urlaub']; teile.append(f"Betriebsferien {a:%d.%m.}–{b:%d.%m.%Y}: Menge reicht bis zur ersten Abholung danach ({f(x)}).")
    teile.append("\nEinkaufsliste:")
    teile+= [f"{z}: {kg(m)}" for z,m in e['menge'].items() if m]
    nicht=[z for z,m in e['menge'].items() if not m]
    if nicht: teile.append("Nicht nötig: "+", ".join(nicht)+" (reicht bis zur nächsten Fahrt).")
    if e['vorschau']: teile.append("\nVorschau: gilt, wenn die vorige Bestellung wie geplant gekauft wurde.")
    teile.append(f"\nErledigt? Claude sagen: „{e['h']} erledigt“ oder neuen Bestand melden. Bis dahin bleibt der Termin stehen.")
    teile.append(f"\nBestand vom {STAND:%d.%m.%Y}, Plan {FUT[-1][1]} g pro BARF-Tag, Bestellmengen mit {FUT[-1][1]+PUFFER} g gerechnet. Nach dem Einkauf neuen Bestand an Claude melden.")
    # Termin steht vom Erinnerungstag bis zum spätesten Abholtag; ist die fällige Fahrt nicht erledigt, wächst er täglich mit (Ariane, 12.12.2026)
    bis=max(e['abhol'],e['datum']); ueber=not e['vorschau'] and HEUTE>bis
    if ueber: bis=HEUTE
    titel=("Überfällig: " if ueber else "")+(f"Barfgold besorgen (bis {f(e['abhol'])})" if h=="Barfgold" else f"BARF bestellen: {h} (abholen bis {f(e['abhol'])})")
    L+=['BEGIN:VEVENT',f"UID:barf-{slug(h)}-{e['datum']:%Y%m%d}@barf",f'DTSTAMP:{now}',
        f"DTSTART;VALUE=DATE:{e['datum']:%Y%m%d}",f"DTEND;VALUE=DATE:{bis+dt.timedelta(1):%Y%m%d}",
        f"SUMMARY:{esc(titel)}",f"DESCRIPTION:{esc(chr(10).join(teile))}",'TRANSP:TRANSPARENT',
        'BEGIN:VALARM','ACTION:DISPLAY',f"DESCRIPTION:{esc(titel)}",'TRIGGER;RELATED=START:PT9H','END:VALARM','END:VEVENT']
L.append('END:VCALENDAR')
neu='\r\n'.join(fold(x) for x in L)+'\r\n'
ohne=lambda t:re.sub(r'DTSTAMP:\S+','',t)
alt=open('barf.ics',encoding='utf-8',newline='').read() if os.path.exists('barf.ics') else ''
if ohne(alt)!=ohne(neu): open('barf.ics','w',encoding='utf-8',newline='').write(neu)  # nur bei echter Änderung schreiben
