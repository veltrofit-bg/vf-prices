import csv, io, json, re, statistics, tempfile, zipfile, urllib.request, datetime, pathlib
from zoneinfo import ZoneInfo
from collections import defaultdict
now=datetime.datetime.now(ZoneInfo("Europe/Sofia")).date()
# Ordinary EUR prices only. Exact retail sizes for packaged goods.
rules=[
 ("овес",r"овесени ядки",500,False),
 ("скир",r"скир|skyr",400,False),
 ("котидж",r"котидж|cottage",200,False),
 ("банан",r"банани?",1000,True),
 ("ябъл",r"ябълк[аи]",1000,True),
 ("домат",r"домати?",1000,True),
 ("краставиц",r"краставиц[аи]",1000,True),
 ("морков",r"моркови?",1000,True),
 ("круш",r"круш[аи]",1000,True),
 ("чушк",r"чушк[аи]",1000,True),
 ("картоф",r"картофи?",1000,True),
 ("ориз",r"ориз",1000,True),
 ("леща",r"леща",500,False),
 ("леща1кг",r"леща",1000,False),
 ("киноа",r"киноа",300,False),
 ("тиквен",r"тиквено семе",200,False),
 ("боровин",r"боровинки",125,False),
 ("брокол",r"броколи",400,False),
 ("олио",r"слънчогледово олио|олио",1000,False),
 ("зехтин",r"зехтин",500,False)]
rules=[(k,re.compile(r"(?<![а-яa-z])(?:"+pat+r")(?![а-яa-z])"),g,b) for k,pat,g,b in rules]
reject=re.compile(r"сок|смути|сушен|консерв|маринов|буркан|пюре|кетчуп|сос|паста|шоколад|десерт|бискв|чипс|аромат|напитка|нектар|микс|салат|пълнен|компот|плодово|ванилия|ягодов|протеинов бар|с вкус|разтворим|[0-9]\s*[хx*]")
unit=re.compile(r"(\d+(?:[.,]\d+)?)\s*(кг|kg|грам|гр|г|g|мл|ml|л|l)(?![а-яa-z])")
from functools import lru_cache
@lru_cache(maxsize=60000)
def match(name):
 n=" ".join(name.lower().split())
 if reject.search(n) or re.search(r"бебе|б-ти|кекс|крем|белени|мармалад|сладко|маслин|турши|чери|суши|куверт|мокри|брашно|каша|салама|замразени картоф|пържен|зехтин с |торта|люти|чипс|тоалет|шампоан|помас|палмов|рафично|рапич|царевич|сусам|гроздо|пудинг|вафл",n):return
 if re.match(r"^яйца\b",n) and re.search(r"\b10\s*бр",n) and re.search(r"\b[mм]\b",n) and not re.search(r"пъдп|[+xх*]\s*\d",n):return "яйцаМ"
 if not re.search(r"\d\s*(кг|kg|г|g|мл|ml|л|l)",n) and re.search(r"\b(кг|kg)\b",n) and not re.search(r"бр\b|опаков",n):n=re.sub(r"\b(кг|kg)\b","1 кг",n)
 if not re.match(r"^(овесени|скир|skyr|сирене котидж|котидж|cottage|банан|ябълк|домат|краставиц|морков|круш|чушк|картоф|ориз|леща|киноа|тиквено|боровин|броколи|олио|слънчогледово олио|зехтин)",n):return
 hits=unit.findall(n)
 if len(hits)!=1:return
 v,u=hits[0];g=round(float(v.replace(",","."))*(1000 if u in ("кг","kg","л","l") else 1),3)
 for k,pat,size,bulk in rules:
  if size!=g or (k in ("олио","зехтин"))!=(u in ("мл","ml","л","l")):continue
  if pat.search(n) and (not bulk or pat.match(n)):return k
def read(z):
 shown=0
 out=defaultdict(list)
 if sum(i.file_size for i in z.infolist())>4_000_000_000:raise ValueError("archive size")
 for f in z.infolist():
  if not f.filename.lower().endswith(".csv"):continue
  prices=defaultdict(set)
  with z.open(f) as raw:
   stream=io.TextIOWrapper(raw,encoding="utf-8-sig",newline="")
   header=stream.readline().lower()
   if shown<2:
    print("Header:",repr(header[:500]));shown+=1
   if "цена" not in header or "промо" not in header:continue
   delim=";" if header.count(";")>=6 else ","
   h=next(csv.reader([header],delimiter=delim))
   if len(h)!=7 or "цена" not in h[5] or "промо" in h[5] or "лв" in h[5]:continue
   if "продукт" not in h[2] and "стока" not in h[2]:continue
   for row in csv.reader(stream,delimiter=delim):
    if len(row)!=7 or not re.fullmatch(r"\d+(?:\.\d{1,2})?",row[5]):continue
    v=float(row[5])
    if not .1<=v<=45:continue
    k=match(row[2])
    if k:prices[k].add((row[3],v))
  for k,vals in prices.items():out[k].append(statistics.median(v for _,v in vals))
 print("Coverage",[(k,len(v)) for k,v in out.items()])
 return {k:round(statistics.median(v),2) for k,v in out.items() if len(v)>=3}
assert match("Овесени ядки 500 г")=="овес" and not match("Овесени ядки 200 г")
assert match("Банани 1 кг")=="банан" and not match("Сок ябълки 1 л")
def download(day):
 host="https://www.kolkostruva.bg"
 req=urllib.request.Request(host+"/opendata_files/"+day+".zip",headers={"User-Agent":"VELTROFIT-PriceMonitor/1.0 (+https://github.com/veltrofit-bg/vf-prices)","Accept":"application/zip, application/octet-stream, */*"})
 try:return urllib.request.urlopen(req,timeout=90)
 except urllib.error.HTTPError as e:
  print("Download status",e.code,e.headers.get("Content-Type"),e.headers.get("Server"))
  if e.code==403:raise SystemExit("Public archive unavailable to this runner")
  raise
assert match("краставица произход Гърция кг")=="краставиц"
assert match("леща 1кг")=="леща1кг"
assert not match("пюре моркови 1 кг")
assert match("яйца джени м хартия 10бр")=="яйцаМ"
assert not match("яйца джени м хартия 6бр")
for delay in (1,2,3):
 day=(now-datetime.timedelta(days=delay)).isoformat()
 try:
  with download(day) as r,tempfile.TemporaryFile() as tmp:
   while chunk:=r.read(1048576):
    tmp.write(chunk)
    if tmp.tell()>500_000_000:raise ValueError("size")
   with zipfile.ZipFile(tmp) as z:data=read(z)
  print("Matched:",day,sorted(data.items()))
  if len(data)<3:continue
  previous=pathlib.Path("prices.json")
  if previous.exists() and json.loads(previous.read_text(encoding="utf8"))["day"]>day:raise SystemExit("Newer data exists")
  pathlib.Path("prices.json").write_text(json.dumps(dict(day=day,eur=data),ensure_ascii=False,sort_keys=True),encoding="utf8")
  break
 except (OSError,ValueError,csv.Error,zipfile.BadZipFile) as e:print("Error:",day,type(e).__name__,getattr(e,"code",""))
else:raise SystemExit("No validated prices. Keep previous file.")
