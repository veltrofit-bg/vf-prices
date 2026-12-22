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
from functools import lru_cache
groups={
 "16":"пилешко филе:филе|гърди","17":"пилешки бут:бут","18":"свинска плешка:плешк","19":"свински бут:бут","21":"свински врат:врат","22":"свинско за готвене:готвене",
 "29":"скумрия:скумрия;пъстърва:пъстърва;лаврак:лаврак;ципура:ципура;шаран:шаран;хек филе:хек.*филе|филе.*хек;сьомга филе:сьомга.*филе|филе.*сьомга",
 "6":r"прясно мляко 1.5%:1[.,]5\s*%;прясно мляко 3.6%:3[.,]6\s*%;прясно мляко 3.5%:3[.,]5\s*%",
 "7":r"кисело мляко 3.6%:3[.,]6\s*%;кисело мляко 2%:(?<![\d.,])2([.,]0)?\s*%;кисело мляко 0.1%:0[.,]1\s*%",
 "9":"краве сирене:крав;овче сирене:овче","11":"кашкавал:кашкавал","13":"извара:извара;котидж:котидж|cottage",
 "3":"ръжен хляб:ръжен;типов хляб:типов;бял хляб:бял","33":"боб:боб|фасул","36":"макарони:макарони","37":"спагети:спагети",
 "51":"портокал:^портокал","57":r"зеле:^зеле\b"}
groups["30"]=groups["29"];groups["14"]=groups["13"]
patterns={c:[(k,re.compile(p)) for k,p in (s.split(":") for s in spec.split(";"))] for c,spec in groups.items()}
@lru_cache(maxsize=60000)
def extra(c,name):
 if c not in patterns:return
 n=name.lower().strip()
 if re.search(r"марин|пушен|паниран|сушен|колбас|смес|имитира|слайс|безлакт|био|козе|сьомгов|консерв|пакет от|\d\s*[xх*+]\s*\d|зелен боб|кисело зеле|сок|с кост|с кокал|пържола от бут",n):return
 if c in ("6","7") and not re.search("мл|йогурт",n):return
 if c in ("29","30") and "филе" in n and not re.search("сьомга|хек",n):return
 hits=unit.findall(n)
 bulk=False
 if re.search(r"(?<![а-яa-z])(?:кг|kg)\b",n) and (not hits or re.search(r"\d+-\d+ *кг$",n)):
  if c not in ("16","17","18","19","21","22","29","30","9","11","13","14","51","57"):return
  g=1000;bulk=True
 elif len(hits)==1:
  v,u=hits[0]
  if (c=="6")!=(u in ("мл","ml","л","l")):return
  g=round(float(v.replace(",","."))*(1000 if u in ("кг","kg","л","l") else 1),3)
  if g not in (100,125,150,180,200,250,300,350,375,400,450,500,600,650,700,750,800,900,1000):return
 else:return
 for k,p in patterns[c]:
  if p.search(n):return (k,int(g),bulk)
assert not extra("30","сьомгова пъстърва кг")
assert not extra("27","колбас телешки 400г")
assert extra("7","кисело мляко 3,6% 400г")[1]==400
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
    a=extra(row[4].strip(),row[2])
    if a and .35<=v*1000/a[1]<=50:prices[a].add((row[3],v))
    k=match(row[2])
    if k:prices[k].add((row[3],v))
  for k,vals in prices.items():out[k].append(statistics.median(v for _,v in vals))
 packs={}
 for key,vals in out.items():
  if isinstance(key,str):continue
  k,g,b=key
  if len(vals)>=3 and len(vals)>packs.get(k,{}).get("sources",0):
   packs[k]=dict(g=g,p=round(statistics.median(vals),2),bulk=b,sources=len(vals))
 print("Extras",packs)
 return {k:round(statistics.median(v),2) for k,v in out.items() if isinstance(k,str) and len(v)>=3},packs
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
   with zipfile.ZipFile(tmp) as z:data,packs=read(z)
  print("Matched:",day,sorted(data.items()))
  if len(data)<3:continue
  previous=pathlib.Path("prices.json")
  if previous.exists() and json.loads(previous.read_text(encoding="utf8"))["day"]>day:raise SystemExit("Newer data exists")
  pathlib.Path("prices.json").write_text(json.dumps(dict(day=day,eur=data,packs=packs),ensure_ascii=False,sort_keys=True),encoding="utf8")
  break
 except (OSError,ValueError,csv.Error,zipfile.BadZipFile) as e:print("Error:",day,type(e).__name__,getattr(e,"code",""))
else:raise SystemExit("No validated prices. Keep previous file.")
