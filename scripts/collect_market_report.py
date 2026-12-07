"""Fetch dated public PSX reports server-side; keep only real observations."""
import json
import math
import re
import sys
from datetime import datetime, timezone, date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

DPS = "https://dps.psx.com.pk"
SBP = "https://www.sbp.org.pk/"
FLOWS = "https://www.investify.pk/fipi-lipi"
SYMBOLS = ["FFC","EFERT","FATIMA","ENGROH","FCCL","AKBL","FFL","MARI","AGL","PIAHCLA"]
TIMEZONE = ZoneInfo("Asia/Karachi")
MAX_BYTES = 18_000_000

def now():
    return datetime.now(timezone.utc).isoformat()

def request(url, data=None):
    headers = {"User-Agent":"PortfolioDailyReport/2.0 (public market data)", "Accept":"*/*", "Referer":DPS+"/"}
    body = None
    if data is not None:
        body = urlencode(data).encode()
        headers.update({"Content-Type":"application/x-www-form-urlencoded", "X-Requested-With":"XMLHttpRequest"})
    with urlopen(Request(url, data=body, headers=headers), timeout=18) as response:
        raw = response.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:
            raise ValueError("Source response too large")
        return raw.decode("utf-8", errors="replace")

class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables=[]
        self.table=None
        self.row=None
        self.cell=None
        self.text=[]
        self.ignore=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ("script","style"):
            self.ignore+=1
        if tag=="table":
            self.table=[]
            self.tables.append(self.table)
        elif tag=="tr" and self.table is not None:
            self.row=[]
            self.table.append(self.row)
        elif tag in ("td","th") and self.row is not None:
            self.cell={"attrs":a,"text":"","tag":tag}
            self.row.append(self.cell)
    def handle_data(self,text):
        if not self.ignore:
            self.text.append(text)
        if self.cell is not None:
            self.cell["text"]+=text
    def handle_endtag(self,tag):
        if tag in ("script","style"):
            self.ignore=max(0,self.ignore-1)
        if tag in ("td","th"): self.cell=None
        elif tag=="tr": self.row=None
        elif tag=="table": self.table=None

def parse(html):
    parser=Tables()
    parser.feed(html)
    parser.close()
    return parser

def num(value):
    if value is None: return None
    s=str(value).strip().replace(",","").replace("−","-").replace("–","-").replace("$","").replace("%","")
    if s.startswith("(") and s.endswith(")"): s="-"+s[1:-1]
    m=re.fullmatch(r"([+-]?\d+(?:\.\d+)?)\s*([KMB]?)",s,re.I)
    if not m: return None
    n=float(m[1])*{"":1,"K":1e3,"M":1e6,"B":1e9}[m[2].upper()]
    return n if math.isfinite(n) else None

def value(cell):
    a=cell["attrs"]
    return a.get("data-value") or a.get("data-order") or cell["text"].strip()

def series(symbol):
    rows=json.loads(request(DPS+"/timeseries/eod/"+symbol)).get("data",[])
    result={}
    for row in rows:
        if len(row)<2 or not isinstance(row[0],(int,float)): continue
        day=datetime.fromtimestamp(row[0],timezone.utc).date().isoformat()
        price=num(row[1])
        if price is not None and price>0 and day<=datetime.now(TIMEZONE).date().isoformat():
            result[day]=(price,num(row[2]) if len(row)>2 else None,num(row[3]) if len(row)>3 else None)
    return result

def prices(html, historical=True):
    """The portal serves self-describing data cells. Fallback to published column order."""
    parsed=parse(html)
    output=[]
    for table in parsed.tables:
        rows=[]
        for cells in table:
            if len(cells)<8 or cells[0]["tag"]!="td": continue
            byname={re.sub(r"[^a-z]","",c["attrs"].get("data-name","").lower()):value(c) for c in cells if c["attrs"].get("data-name")}
            symbol=(byname.get("symbol") or cells[0]["text"]).strip().upper()
            if not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,19}",symbol): continue
            fallback={"ldcp":1,"open":2,"high":3,"low":4,"close":5,"change":6,"volume":8 if len(cells)>8 else 7} if historical else {"ldcp":3,"open":4,"high":5,"low":6,"close":7,"change":8,"volume":10}
            def get(k):
                v=byname.get(k)
                if v is None and fallback[k]<len(cells): v=value(cells[fallback[k]])
                return num(v)
            prev,close,volume=get("ldcp"),get("close"),get("volume")
            if prev is None or close is None or prev<0 or close<=0 or volume is None or volume<0 or not volume.is_integer():continue
            change=get("change")
            if change is not None and abs(change-(close-prev))>.021:continue
            rows.append({"symbol":symbol,"ldcp":prev,"open":get("open"),"high":get("high"),"low":get("low"),"close":close,"change":round(close-prev,6),"volume":int(volume)})
        if len(rows)>len(output):output=rows
    unique={r["symbol"]:r for r in output}
    if len(unique)<80:raise ValueError("PSX price table did not contain enough valid rows")
    return list(unique.values())

def anchors(stocks,day):
    by={r["symbol"]:r for r in stocks}
    matched=0
    for symbol in ("FFC","OGDC","MEBL","UBL"):
        if symbol not in by:continue
        try:
            row=series(symbol).get(day)
            if row and abs(row[0]-by[symbol]["close"])<=.021:matched+=1
        except Exception:pass
        if matched>=2:return
    raise ValueError("Price table could not be confirmed against two dated PSX securities")

def screener(html,stocks):
    by={r["symbol"]:r for r in stocks}
    best=[]
    for table in parse(html).tables:
        rows=[]
        for cells in table:
            if len(cells)<5 or cells[0]["tag"]!="td":continue
            symbol=cells[0]["text"].strip().upper()
            if symbol not in by:continue
            cap=num(value(cells[3]));close=num(value(cells[4]))
            if cap is None or close is None or cap<=0 or close<=0 or abs(close-by[symbol]["close"])>.021:continue
            # Only use exact numeric raw capitalization, not rounded K/M/B display.
            raw=str(value(cells[3])).strip()
            if re.search(r"[KMB]$",raw,re.I):continue
            rows.append({"symbol":symbol,"marketCap":cap,"close":close})
        if len(rows)>len(best):best=rows
    return list({r["symbol"]:r for r in best}.values())

def fx_rate(html,day):
    plain=" ".join(" ".join(parse(html).text).split())
    m=re.search(r"USD\s*/\s*PKR\s*Rates.{0,120}?As\s+on\s+(\d{1,2})\s*[- ]\s*([A-Za-z]+)\s*[- ]\s*(\d{4}).{0,100}?M2M\s+Revaluation\s+Rate\s*([\d.]+)",plain,re.I)
    if not m:return None
    try:
        stamp=datetime.strptime(m[1]+" "+m[2]+" "+m[3],"%d %b %Y").date().isoformat()
    except ValueError:
        try:stamp=datetime.strptime(m[1]+" "+m[2]+" "+m[3],"%d %B %Y").date().isoformat()
        except ValueError:return None
    rate=num(m[4])
    if stamp!=day or rate is None or rate<=0:return None
    return {"date":day,"rate":rate,"source":SBP,"method":"SBP M2M revaluation rate","fetchedAt":now()}

CLIENTS={"foreign corporates":("FIPI","FOREIGN CORPORATES"),"overseas pakistanis":("FIPI","OVERSEAS PAKISTANI"),"foreign individuals":("FIPI","FOREIGN INDIVIDUALS"),"individuals":("LIPI","INDIVIDUALS"),"companies":("LIPI","COMPANIES"),"banks and dfis":("LIPI","BANKS / DFI"),"nbfcs":("LIPI","NBFC"),"mutual funds":("LIPI","MUTUAL FUNDS"),"insurance companies":("LIPI","INSURANCE COMPANIES"),"brokers (proprietary)":("LIPI","BROKER PROPRIETARY TRADING"),"other organisations":("LIPI","OTHER ORGANIZATION")}

def investor_flows(html,day):
    parsed=parse(html)
    plain=" ".join(" ".join(parsed.text).split())
    # Verify the explicitly dated *daily* table, never monthly or weekly totals.
    m=re.search(r"Net flows by investor type,\s*(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s*(\d{1,2}\s+[A-Za-z]+\s+\d{4})",plain,re.I)
    if not m:return None
    if datetime.strptime(m[1],"%d %B %Y").date().isoformat()!=day:return None
    for table in parsed.tables:
        if not any(len(row)==3 and "investor type" in row[0]["text"].lower() and "USD" in row[1]["text"] for row in table):continue
        groups={"FIPI":[],"LIPI":[]}
        for row in table:
            if len(row)!=3:continue
            key=" ".join(row[0]["text"].lower().split())
            if key not in CLIENTS:continue
            usd=num(row[1]["text"]);pkr=num(row[2]["text"].replace("Rs","").strip())
            if usd is None:continue
            dataset,client=CLIENTS[key]
            groups[dataset].append({"clientType":client,"marketType":"EQUITY","kind":"detail","usd":usd,"netValue":pkr,"buyVolume":None,"sellVolume":None,"netVolume":None,"buyValue":None,"sellValue":None})
        if len(groups["FIPI"])!=3 or len(groups["LIPI"])!=8:continue
        return {"date":day,"coverage":"equity-only","sourceId":"investify","sourceName":"Investify (NCCPL republication)","sourceUrl":FLOWS,"fetchedAt":now(),"reports":[{"dataset":k,"rows":rows,"activityTotals":[{"clientType":r["clientType"],"usd":r["usd"]} for r in rows]} for k,rows in groups.items()]}
    return None


def request_variants(*urls):
    last=None
    for url in urls:
        try:return request(url)
        except Exception as e:
            last=e
            print("Source failed:",url,str(e),flush=True)
    raise last

def page_stamp(plain):
    pattern=r"As of\s+(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)(?:day)?\s*,\s*)?([A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4})\s+(\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?)"
    m=re.search(pattern,plain,re.I)
    if not m:return None
    stamp=m[1].replace(",","")
    for fmt in ("%b %d %Y","%B %d %Y"):
        try:
            day=datetime.strptime(stamp,fmt).date().isoformat()
            if day>datetime.now(TIMEZONE).date().isoformat():return None
            return day,day+" "+m[2].strip()
        except ValueError:pass
    return None

def index_snapshot(html):
    parsed=parse(html)
    plain=" ".join(" ".join(parsed.text).split())
    stamp=page_stamp(plain)
    if not stamp:raise ValueError("PSX index page has no explicit trading timestamp")
    day,asof=stamp
    for table in parsed.tables:
        for cells in table:
            if len(cells)<6 or cells[0]["text"].strip().upper()!="KSE100":continue
            close,change=num(value(cells[3])),num(value(cells[4]))
            if close is None or change is None or close<=0 or close-change<=0:continue
            stocks=[]
            for constituents in parsed.tables:
                for row in constituents:
                    if len(row)<9 or row[0]["tag"]!="td":continue
                    symbol=row[0]["text"].strip().upper()
                    if not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,19}",symbol):continue
                    prev,price,delta,volume=(num(value(row[i])) for i in (2,3,4,8))
                    if None in (prev,price,delta,volume) or price<=0 or prev<0 or volume<0 or not volume.is_integer() or abs(price-prev-delta)>.021:continue
                    stocks.append({"symbol":symbol,"ldcp":prev,"open":None,"high":None,"low":None,"close":price,"change":round(price-prev,6),"volume":int(volume)})
            return day,close,round(close-change,6),None,asof,list({x["symbol"]:x for x in stocks}.values())
    raise ValueError("KSE100 row not found in the dated index page")

def company_snapshot(html,symbol,day):
    plain=" ".join(" ".join(parse(html).text).split())
    stamp=page_stamp(plain)
    if not stamp or stamp[0]!=day:return None
    quote=re.search(r"Rs\.\s*([\d,.]+)\s+([+-]?[\d,.]+)\s*\(\s*[+-]?[\d,.]+%\s*\)",plain,re.I)
    if not quote:return None
    tail=plain[quote.end():]
    ldcp=re.search(r"\bLDCP\s+([\d,.]+)",tail)
    volume=re.search(r"\bVolume\s+([\d,]+)",tail)
    if not ldcp or not volume:return None
    close,change,prev,vol=num(quote[1]),num(quote[2]),num(ldcp[1]),num(volume[1])
    if None in (close,change,prev,vol) or close<=0 or prev<0 or vol<0 or not vol.is_integer() or abs(close-prev-change)>.021:return None
    fields={}
    for field in ("Open","High","Low"):
        m=re.search(r"\b"+field+r"\s+([\d,.]+)",tail)
        fields[field.lower()]=num(m[1]) if m else None
    return {"symbol":symbol,"ldcp":prev,**fields,"close":close,"change":round(close-prev,6),"volume":int(vol),"asOf":stamp[1],"source":DPS+"/company/"+symbol}

def public_snapshot():
    day,close,previous,opening,asof,stocks=index_snapshot(request_variants(DPS+"/indices",DPS+"/indices/"))
    by={r["symbol"]:r for r in stocks}
    # Individual quotes supplement only the requested symbols missing from the dated index table.
    missing=[symbol for symbol in SYMBOLS if symbol not in by]
    from concurrent.futures import ThreadPoolExecutor
    def one(symbol):
        try:return company_snapshot(request_variants(DPS+"/company/"+symbol,DPS+"/company/"+symbol+"/"),symbol,day)
        except Exception as e:print("Company quote unavailable:",symbol,str(e),flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for item in pool.map(one,missing):
            if item:by[item["symbol"]]=item
    return day,close,previous,opening,asof,list(by.values())

def collect():
    today=datetime.now(TIMEZONE).date().isoformat()
    snapshot=False
    try:
        index=series("KSE100")
        days=sorted(index,reverse=True)
        if len(days)<2:raise ValueError("PSX index has no two dated sessions")
        day=days[0]; close,_,opening=index[day];previous=index[days[1]][0]
        if day!=today:raise ValueError("End-of-day endpoint has not published today's session")
        try:
            stocks=prices(request(DPS+"/historical",{"date":day}))
            anchors(stocks,day)
            source=DPS+"/historical"
        except Exception as first:
            print("Historical table unavailable:",str(first),flush=True)
            stocks=prices(request(DPS+"/market-watch"),historical=False)
            anchors(stocks,day)
            source=DPS+"/market-watch"
        asof=day+" end of day";index_source=DPS+"/timeseries/eod/KSE100"
    except Exception as first:
        print("Dated endpoint unavailable; trying public index and company pages:",str(first),flush=True)
        day,close,previous,opening,asof,stocks=public_snapshot()
        source=DPS+"/indices";index_source=source;snapshot=True
    if not stocks:raise ValueError("No same-date stock quotes could be collected")
    fx=None;flows=None;universe=[];notes=[]
    try:
        fx=fx_rate(request(SBP),day)
    except Exception as e:print("FX:",str(e),flush=True)
    # The screener is an undated snapshot. Only accept it for today's confirmed close.
    if day==today:
        try:universe=screener(request(DPS+"/screener/"),stocks)
        except Exception as e:print("Screener:",str(e),flush=True)
    try:flows=investor_flows(request(FLOWS),day)
    except Exception as e:print("Investor flows:",str(e),flush=True)
    if snapshot:notes.append("Public PSX snapshot as of "+asof+" PKT; not necessarily the final closing report. Coverage limited to available verified same-date quotes.")
    if not fx:notes.append("SBP has not supplied a verified rate for the report date.")
    if not flows:notes.append("Dated investor flows unavailable; no other date substituted.")
    if not universe:notes.append("No verified same-date capitalization universe.")
    return {"kind":"share-report-v1","date":day,"fetchedAt":now(),"psxStale":False,"historicalPartial":False,"psx":{"date":day,"fetchedAt":now(),"historicalSource":source,"source":source,"stocks":stocks,"universe":universe,"index":{"date":day,"asOf":asof,"close":close,"previousClose":previous,"open":opening,"change":round(close-previous,6),"source":index_source}},"fx":fx,"shares":{},"activity":flows,"defaultSymbols":SYMBOLS,"notes":notes}

def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=True,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
    tmp.replace(path)

def main(root):
    root.mkdir(parents=True,exist_ok=True)
    (root/"reports").mkdir(exist_ok=True)
    try:
        report=collect()
        day=report["date"]
        archive=root/"reports"/(day+".json")
        # A later partial retrieval must not discard previously confirmed same-day fields.
        if archive.exists():
            old=json.loads(archive.read_text())
            if not report["fx"]:report["fx"]=old.get("fx")
            if not report["activity"]:report["activity"]=old.get("activity")
            if not report["psx"]["universe"]:report["psx"]["universe"]=old.get("psx",{}).get("universe",[])
        write(archive,report)
        write(root/"latest.json",report)
        status={"ok":True,"checkedAt":now(),"latestDate":day,"message":"Most recent verified trading date: "+day}
        print("Collected",day,"stocks",len(report["psx"]["stocks"]),"capitalizations",len(report["psx"]["universe"]),"FX",bool(report["fx"]),"flows",bool(report["activity"]),flush=True)
    except Exception as e:
        status={"ok":False,"checkedAt":now(),"message":"Collection failed; no report from another date has been substituted."}
        print("::warning::Market report collection failed: "+str(e),flush=True)
    write(root/"status.json",status)
    dates=sorted((p.stem for p in (root/"reports").glob("*.json") if re.fullmatch(r"\d{4}-\d{2}-\d{2}",p.stem)),reverse=True)
    write(root/"history.json",{"dates":dates})

if __name__=="__main__":
    main(Path(sys.argv[1]))
