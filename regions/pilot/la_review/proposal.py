import json, csv, math, sys, warnings; warnings.filterwarnings('ignore')
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform
import pyproj
S=sys.argv[1]
t=pyproj.Transformer.from_crs(4326,3310,always_xy=True).transform
def pp(g): h=transform(t,g); return round(4*math.pi*h.area/h.length**2,2)
def simp(g,tol):
    m=mapping(g.simplify(tol, preserve_topology=True))
    def q(c):
        if isinstance(c[0],(int,float)): return [round(c[0],4),round(c[1],4)]
        return [q(x) for x in c]
    return {'type':m['type'],'coordinates':q(m['coordinates'])}
D=json.load(open(S+'/la_review.json')); A=D['areas']
DI={r['district_id']:r for r in csv.DictReader(open('metros/districts.csv')) if r['cbsa']=='31080'}
SDX={r['subdistrict_id']:r for r in csv.DictReader(open('metros/crosswalk_subdistrict_metro.csv')) if r['cbsa']=='31080'}
SG={f['properties']['subarea_id']:shape(f['geometry']).buffer(0) for f in json.load(open('pieces/subareas.geojson'))['features'] if f['properties']['subarea_id'] in SDX}
sd_of={d:[s for s in SDX if SDX[s]['district_id']==d] for d in DI}
# ---- round 2 (owner notes 2026-12-12): Malibu, Palisades and Brentwood to the Westside; Westchester to the South Bay ----
import zipfile, tempfile, os, shapefile
CX={r['community_id']:r for r in csv.DictReader(open('metros/crosswalk_community_metro.csv')) if r['cbsa']=='31080'}
CG={f['properties']['community_id']:shape(f['geometry']).buffer(0) for f in json.load(open('pieces/community_areas.geojson'))['features'] if f['properties']['community_id'] in CX}
tpop={r['tract_geoid']:float(r['pop2025_est']) for r in csv.DictReader(open('pieces/tract_pop2025_metro.csv'))}
CB=os.path.join(sys.argv[2],'cb_2020_us_tract_500k.zip'); TG={}
with tempfile.TemporaryDirectory() as td:
    zipfile.ZipFile(CB).extractall(td); rd=shapefile.Reader(os.path.join(td,'cb_2020_us_tract_500k'))
    for sr in rd.iterShapeRecords():
        g=sr.record.as_dict()['GEOID']
        if g.startswith('06037800') or g=='06037990100': TG[g]=shape(sr.shape.__geo_interface__).buffer(0)
NEWC={'P-C1':('Malibu & Topanga',['06037800406','06037800411','06037800412','06037990100'],['31080-SD010-03']),
      'P-C2':('Agoura Hills & Westlake Village',['06037800325','06037800335'],['06037-03-03774b-01']),
      'P-C3':('Calabasas & Hidden Hills',[],['31080-SD010-02'])}
gone={'31080-SD010-01','31080-SD010-03','06037-03-03774b-01','31080-SD010-02'}
for k,(n,ts,cs) in NEWC.items():
    CG[k]=unary_union([TG[t] for t in ts if t in TG]+[CG[c] for c in cs]); CX[k]={'pop2025':str(int(round(sum(tpop.get(t,0) for t in ts)+sum(float(CX[c]['pop2025']) for c in cs))))}
cal=['P-C1','P-C2','P-C3']; pal=['06037-03-03774a-04']   # Malibu stays with the Las Virgenes-Malibu cities (owner: 'your call')
pal=pal+[c for c in CX if CX[c].get('parent_id')=='31080-SD010' and c not in gone and c!='06037-03-03774a-04']
wch=['06037-02-03748-11','06037-02-03748-08','06037-02-03748-09','31080-SD007-08','31080-SD007-11','06037-02-03748-06']
ven=[c for c in CX if CX[c].get('parent_id')=='31080-SD086' and c not in wch]
NEWSD={'P-SD1':('Pacific Palisades & Brentwood',pal),'P-SD2':('Malibu, Calabasas & Agoura Hills',cal),
       'P-SD3':('Venice, Mar Vista & Palms',ven),'P-SD4':('Westchester, Playa Vista & LAX',wch)}
for k,(n,cs) in NEWSD.items():
    SG[k]=unary_union([CG[c] for c in cs]); SDX[k]={'name':n,'pop2025':str(sum(int(float(CX[c]['pop2025'])) for c in cs)),'district_id':None}
for old in ('31080-SD010','31080-SD086'): del SDX[old]
for d in sd_of: sd_of[d]=[s for s in sd_of[d] if s in SDX]
NEW={ 'P-D1':('Westside & Beverly Hills',['31080-SD005','31080-SD006','P-SD3','31080-SD087','31080-SD054','P-SD1']),
 'P-D10':('South Bay & Westchester',['31080-SD140','31080-SD141','31080-SD142','P-SD4']),
 'P-D11':('West Valley, Malibu & Calabasas',['31080-SD089','31080-SD090','31080-SD091','P-SD2']),
 'P-D2':('Hollywood & Mid-City',['31080-SD119','31080-SD088']),
 'P-D3':('Glendale & Northeast LA',['31080-SD085','31080-SD120']),
 'P-D4':('Downtown, Boyle Heights & East LA',['31080-SD147','31080-SD080','31080-SD082']),
 'P-D5':('Pasadena & the Foothill Cities',['31080-SD026','31080-SD123','31080-SD125']),
 'P-D6':('West San Gabriel Valley',['31080-SD130','31080-SD131','31080-SD122','31080-SD121']),
 'P-D7':('West Covina, Baldwin Park & Diamond Bar',sd_of['31080-D89']+['31080-SD124']),
 'P-D8':('Santa Clarita',['31080-SD015']),
 'P-D9':('Antelope Valley',['31080-SD024','31080-SD025'])}
REPL={'31080-D34','31080-D83','31080-D84','31080-D86','31080-D89','31080-D82','31080-D97','31080-D90','31080-D54'}
PD={}
for d in DI:
    if d not in REPL: PD['P-'+d[6:]]=(DI[d]['name'],sd_of[d],d)
for k,(n,ss) in NEW.items(): PD[k]=(n,ss,None)
allsd=sorted(s for v in PD.values() for s in v[1]); assert allsd==sorted(SDX), ('every sub-district once', set(SDX)^set(allsd))
SMN={'P-S16':('North Orange County',['P-D80','P-D81','P-D94']),'P-S19':('Irvine & South Orange County',['P-D87','P-D93','P-D95','P-D96']),
 'P-S18':('Santa Clarita & Antelope Valley',['P-D8','P-D9']),'P-S24':('San Fernando Valley',['P-D11','P-D57','P-D88']),
 'P-S20':('Westside & South Bay',['P-D1','P-D10','P-D92']),'P-S22':('Central LA & Eastside',['P-D2','P-D85','P-D3','P-D4']),
 'P-S23':('San Gabriel Valley',['P-D5','P-D6','P-D7','P-D91']),'P-S21':('South LA',['P-D66','P-D74','P-D78']),'P-S25':('Long Beach & Gateway Cities',['P-D69','P-D76'])}
assert sorted(x for v in SMN.values() for x in v[1])==sorted(PD)
par={x:s for s,(n,xs) in SMN.items() for x in xs}
feats=[f for f in D['feats'] if f['lv'] not in ('pd','ps','psd')]
for k in [k for k in A if A[k]['lv'] in ('pd','ps','psd','pc')]: del A[k]
for k,(n,ss,old) in PD.items():
    g=unary_union([SG[s] for s in ss]); olds=sorted({SDX[s]['district_id'] for s in ss if SDX[s]['district_id']} | ({'31080-D54'} if 'P-SD1' in ss or 'P-SD2' in ss else set()) | ({'31080-D34'} if 'P-SD3' in ss or 'P-SD4' in ss else set()))
    A[k]={'lv':'pd','name':n,'pop':sum(int(SDX[s]['pop2025']) for s in ss),'parent':par[k],'pp':pp(g),'from':[A[o]['name'] for o in olds],'same':bool(old),
          'oldpp':pp(unary_union([SG[s] for s in sd_of[old]])) if old else None,'parts':len(g.geoms) if g.geom_type=='MultiPolygon' else 1}
    feats.append({'lv':'pd','id':k,'g':simp(g,0.0012)})
oldsm={r['subregion_id']:r['name'] for r in csv.DictReader(open('metros/subregions.csv')) if r['cbsa']=='31080'}
for k,(n,xs) in SMN.items():
    ss=[s for x in xs for s in PD[x][1]]; g=unary_union([SG[s] for s in ss])
    oldd={DI[SDX[s]['district_id']]['subregion_id'] for s in ss if SDX[s]['district_id']} | ({'31080-S24'} if 'P-SD1' in ss or 'P-SD2' in ss else set()) | ({'31080-S20'} if 'P-SD3' in ss or 'P-SD4' in ss else set())
    A[k]={'lv':'ps','name':n,'pop':sum(A[x]['pop'] for x in xs),'parent':None,'pp':pp(g),'from':sorted(oldsm[o] for o in oldd),'same':len(oldd)==1 and set(sd for d in DI if DI[d]['subregion_id']==list(oldd)[0] for sd in sd_of[d])==set(ss)}
    feats.append({'lv':'ps','id':k,'g':simp(g,0.002)})
for s in SDX:
    pk=[k for k,v in PD.items() if s in v[1]][0]
    if s in A: A[s]['pparent']=pk
    else:   # new sub-districts of the draft
        A[s]={'lv':'psd','name':SDX[s]['name'],'pop':int(SDX[s]['pop2025']),'parent':pk,'pparent':pk,'pp':pp(SG[s]),'comms':[(A[c]['name'] if c in A else NEWC[c][0])+' ('+str(round(int(float(CX[c]['pop2025']))/1000))+'k)' for c in NEWSD[s][1]]}
for old in ('31080-SD010','31080-SD086'):
    A[old]['pparent']=None; A[old]['split']=[k for k,(n,cs) in NEWSD.items() if any(CX.get(c,{}).get('parent_id')==old for c in cs)]
for k,(n,ts,cs) in NEWC.items(): A[k]={'lv':'pc','name':n,'pop':int(CX[k]['pop2025']),'parent':[s for s,(nn,ccs) in NEWSD.items() if k in ccs][0],'from':[A[c]['name'] for c in cs]+(['Malibu tracts of Calabasas & Westlake Village (West)'] if k=='P-C1' else ['Westlake Village tracts of Calabasas & Westlake Village (West)'] if k=='P-C2' else [])}
for s in NEWSD: feats.append({'lv':'psd','id':s,'g':simp(SG[s],0.0008)})
D['feats']=feats; json.dump(D,open(S+'/la_review.json','w'),separators=(',',':'))
for k in sorted(PD, key=lambda k:(par[k],k)): print(par[k], k, A[k]['name'], A[k]['pop'], A[k]['pp'], A[k]['parts'], '' if A[k]['same'] else 'NEW from '+', '.join(A[k]['from']))
for k in SMN: print(k, A[k]['name'], A[k]['pop'], 'same' if A[k]['same'] else 'changed')
