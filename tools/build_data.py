"""Somewhere, USA data build: USGS GNIS populated places + 2020 Census places/population.
usage: python3 build4.py <PopulatedPlaces_National.txt>
Writes app/meta.json, app/map.json, app/places/NNN.json (shuffled chunks)."""
import json, math, re, glob, collections, csv, sys, random, os, shutil
from shapely.geometry import shape, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree
base='dl/'
st_meta=list(json.load(open(base+'gnc/geonamescache/data/us_states.json')).values())
states={s['code']:s['name'] for s in st_meta}
name2code={s['name']:s['code'] for s in st_meta}
fips2code={s['fips']:s['code'] for s in st_meta}
pop={}
for f in glob.glob('pl/*.tsv'):
    for line in open(f):
        g,p=line.split('\t'); pop[g]=int(p)
R=math.radians
def conic(y0,y1,rot,cen,k,tx,ty):
    y0,y1=R(y0),R(y1); n=(math.sin(y0)+math.sin(y1))/2; c=1+math.sin(y0)*(2*n-math.sin(y0)); r0=math.sqrt(c)/n
    def raw(l,p):
        r=math.sqrt(max(c-2*n*math.sin(p),0))/n; return r*math.sin(l*n), r0-r*math.cos(l*n)
    cx,cy=raw(R(cen[0]),R(cen[1]))
    def f(lon,lat):
        l=(lon+rot+180)%360-180; px,py=raw(R(l),R(lat)); return tx+k*(px-cx), ty-k*(py-cy)
    return f
k=1070;X,Y=480,250
L48=conic(29.5,45.5,96,(-0.6,38.7),k,X,Y)
AK=conic(55,65,154,(-2,58.5),0.35*k,X-0.307*k,Y+0.201*k)
HI=conic(8,18,157,(-3,19.9),k,X-0.205*k,Y+0.212*k)
proj=lambda st,lon,lat:(AK if st=='AK' else HI if st=='HI' else L48)(lon,lat)
gj=json.load(open(base+'counties.json'))
geoms=[];meta=[];bystate=collections.defaultdict(list);cname={}
def cfull(pr,st):
    cn=pr['NAME'];ls=pr.get('LSAD','')
    if st=='DC': return 'District of Columbia'
    return {'County':cn+' County','Parish':cn+' Parish','Borough':cn+' Borough','CA':cn+' Census Area','Cty&Bor':cn+' City and Borough','Muny':cn+' Municipality','city':cn+' (independent city)'}.get(ls,(cn+' '+ls).strip())
for f in gj['features']:
    pr=f['properties'];st=fips2code.get(pr['STATE'])
    if not st: continue
    g=shape(f['geometry']); geoms.append(g); meta.append((st,cfull(pr,st))); bystate[st].append(g)
    cname[pr['STATE']+pr['COUNTY']]=cfull(pr,st)
tree=STRtree(geoms)
def county_at(lon,lat):
    p=Point(lon,lat)
    for i in tree.query(p):
        if geoms[i].contains(p): return meta[i][1]
    return meta[tree.nearest(p)][1]
paths={}
for st,gs in bystate.items():
    u=unary_union(gs).simplify(0.08 if st=='AK' else 0.03, preserve_topology=True)
    d=''
    for p in ([u] if u.geom_type=='Polygon' else u.geoms):
        if p.area<(0.05 if st=='AK' else 0.002): continue
        d+='M'+'L'.join('%.1f,%.1f'%proj(st,x,y) for x,y in p.exterior.coords)+'Z'
    paths[st]=d
gn=[c for c in json.load(open(base+'gnc/geonamescache/data/cities500.json')).values() if c['countrycode']=='US']
gtree=STRtree([Point(c['longitude'],c['latitude']) for c in gn])
tzs=[];tzi={}
def tz_at(lon,lat):
    t=gn[gtree.nearest(Point(lon,lat))]['timezone']
    if t not in tzi: tzi[t]=len(tzs); tzs.append(t)
    return tzi[t]
def norm(s):
    s=s.lower().replace('’',"'")
    s=re.sub(r'\b(saint|ste?)\.?\b','st',s); s=re.sub(r'\bmount\b','mt',s); s=re.sub(r'\bfort\b','ft',s)
    return re.sub(r'[^a-z0-9]','',s.encode('ascii','ignore').decode() or s)
def km(a,b,c,d):
    x=math.radians(d-b)*math.cos(math.radians((a+c)/2)); y=math.radians(c-a); return 6371*math.hypot(x,y)
# GNIS
places=[]  # dict
gidx=collections.defaultdict(list)
for r in csv.DictReader(open(sys.argv[1],encoding='utf-8-sig'),delimiter='|'):
    st=name2code.get(r['state_name'])
    if not st: continue
    lat,lon=float(r['prim_lat_dec']),float(r['prim_long_dec'])
    co=cname.get(r['state_numeric']+r['county_numeric']) or county_at(lon,lat)
    d={'n':r['feature_name'],'st':st,'co':co,'pop':None,'lat':lat,'lon':lon,'ty':'g'}
    gidx[(st,norm(d['n']))].append(len(places)); places.append(d)
print('gnis',len(places))
LS={'25':'c','43':'t','47':'v','21':'b','57':'p','53':'c','37':'m'}
SUF=re.compile(r' (consolidated government|metropolitan government|metro government|unified government|city and borough|urban county|municipality|corporation|village|borough|city|town|CDP)$')
matched=added=0;used=set()
for line in open(base+'2020_Gaz_place_national.txt',encoding='utf-8'):
    f=[x.strip() for x in line.split('\t')]
    if f[0]=='USPS' or f[0] not in states: continue
    st,geoid,name,lsad,fs=f[0],f[1],f[3],f[4],f[5]
    nm=SUF.sub('',name.replace(' (balance)',''))
    lat,lon=float(f[10]),float(f[11]); area=float(f[6])/1e6
    ty='p' if fs=='S' or lsad=='57' else LS.get(lsad,'c')
    lim=max(8,1.5*math.sqrt(area))
    best=None
    for i in gidx.get((st,norm(nm)),[]):
        if i in used: continue
        dd=km(lat,lon,places[i]['lat'],places[i]['lon'])
        if dd<=lim and (best is None or dd<best[0]): best=(dd,i)
    if best:
        p=places[best[1]];used.add(best[1]);p['pop']=pop[geoid];p['ty']=ty;p['n']=nm;matched+=1
    else:
        places.append({'n':nm,'st':st,'co':county_at(lon,lat),'pop':pop[geoid],'lat':lat,'lon':lon,'ty':ty});added+=1
print('census matched',matched,'added',added,'total',len(places))
# ranks among counted places per state
for st in states:
    lst=sorted([p for p in places if p['st']==st and p['pop'] is not None],key=lambda p:-p['pop'])
    for i,p in enumerate(lst): p['rk']=i+1
counted={st:sum(1 for p in places if p['st']==st and p['pop'] is not None) for st in states}
total={st:sum(1 for p in places if p['st']==st) for st in states}
rows=[]
for p in places:
    x,y=proj(p['st'],p['lon'],p['lat'])
    rows.append([p['n'],p['st'],p['co'],p['pop'],round(p['lat'],4),round(p['lon'],4),round(x,1),round(y,1),tz_at(p['lon'],p['lat']),p['ty'],p.get('rk',0)])
random.Random(1776).shuffle(rows)
CH=2000
shutil.rmtree('app/places',ignore_errors=True);os.makedirs('app/places')
n=0
for i in range(0,len(rows),CH):
    open('app/places/%03d.json'%n,'w',encoding='utf-8').write('[\n'+',\n'.join(json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in rows[i:i+CH])+'\n]\n'); n+=1
json.dump({'states':states,'paths':paths,'tz':tzs},open('app/map.json','w'),separators=(',',':'))
json.dump({'total':len(rows),'chunk':CH,'chunks':n,'counted':counted,'perState':total,'withPop':sum(r[3] is not None for r in rows)},open('app/meta.json','w'),separators=(',',':'))
print('chunks',n,collections.Counter(r[9] for r in rows))
