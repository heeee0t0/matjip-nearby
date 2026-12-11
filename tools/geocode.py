import json, csv, sys, re, collections
geo, src, out = sys.argv[1:4]
g = json.load(open(geo))
def ring_c(r):
    a=cx=cy=0
    for (x0,y0),(x1,y1) in zip(r, r[1:]+r[:1]):
        c=x0*y1-x1*y0; a+=c; cx+=(x0+x1)*c; cy+=(y0+y1)*c
    a/=2
    return (abs(a), cx/(6*a), cy/(6*a)) if a else (0, r[0][0], r[0][1])
def feat_c(geom):
    polys = geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']]
    A=X=Y=0
    for p in polys:
        a,x,y=ring_c(p[0]); A+=a; X+=a*x; Y+=a*y
    return A, X/A, Y/A
SIDO = {'서울':'서울특별시','부산':'부산광역시','대구':'대구광역시','인천':'인천광역시','광주':'광주광역시','대전':'대전광역시','울산':'울산광역시','세종':'세종특별자치시','경기':'경기도','강원':'강원특별자치도','충북':'충청북도','충남':'충청남도','전북':'전라북도','전남':'전라남도','경북':'경상북도','경남':'경상남도','제주':'제주특별자치도'}
def sido_of(tok):
    if tok.startswith('충청북') : return '충청북도'
    if tok.startswith('충청남') : return '충청남도'
    if tok.startswith('전라북') or tok.startswith('전북'): return '전라북도'
    if tok.startswith('전라남') : return '전라남도'
    if tok.startswith('경상북') : return '경상북도'
    if tok.startswith('경상남') : return '경상남도'
    return SIDO.get(tok[:2])
dong = collections.defaultdict(list)   # (sido, sggnm-no-space) -> [(dongname, area, x, y)]
for f in g['features']:
    p=f['properties']; a,x,y=feat_c(f['geometry'])
    dong[(p['sidonm'], p['sggnm'].replace(' ',''))].append((p['adm_nm'].split()[-1], a, x, y))
def sgg_c(lst):
    A=sum(d[1] for d in lst); return (sum(d[1]*d[2] for d in lst)/A, sum(d[1]*d[3] for d in lst)/A)
rows=list(csv.DictReader(open(src, encoding='utf-8')))
res=[]; stat=collections.Counter(); miss=[]
for r in rows:
    addr=(r['주소'] or '').strip(); fixed=addr
    for a,b in [('청원군','청주시 청원구'),('광영시','광양시'),('경상북도 문경읍','경상북도 문경시 문경읍')]: fixed=fixed.replace(a,b)
    if '군위군' in fixed: fixed='대구광역시 군위군 '+fixed.split('군위군',1)[1]
    toks=fixed.split()
    lat=lng=None; prec=''; region=''
    sd = sido_of(toks[0]) if toks else None
    if sd:
        # candidate sgg keys: tok1, tok1+tok2
        cands=[]
        if len(toks)>2: cands.append(toks[1]+toks[2])
        if len(toks)>1: cands.append(toks[1])
        key=None
        for c in cands:
            if (sd,c) in dong: key=(sd,c); break
        if not key and len(toks)>1:  # e.g. 세종 has sggnm 세종시; or city with gu not given
            ks=[k for k in dong if k[0]==sd and (k[1].startswith(toks[1]) or toks[1].startswith(k[1]))]
            if sd=='세종특별자치시': ks=[k for k in dong if k[0]==sd]
            if ks:
                region=sd+' '+toks[1]
                lst=sum((dong[k] for k in ks),[]); x,y=sgg_c(lst); lng,lat=x,y; prec='시군구'
        if key:
            region=sd+' '+key[1]
            lst=dong[key]; hit=None
            for t in toks[1:]:
                t2=re.sub(r'[\(\),]','',t)
                if re.search(r'(읍|면|동)$', t2):
                    m=[d for d in lst if d[0]==t2 or re.sub(r'\d+','',d[0])==t2]
                    if m: hit=m; break
            if hit: x,y=sgg_c(hit); prec='읍면동'
            else: x,y=sgg_c(lst); prec='시군구'
            lng,lat=x,y
    if lat is None: miss.append(addr)
    stat[prec or '실패']+=1
    res.append([r[' 등록번호'].strip(), r['상호'].strip(), r['업종'].strip(), addr, (r['메뉴'] or '').strip(),
                round(lat,5) if lat else None, round(lng,5) if lng else None, prec, region])
print(stat); print(miss[:40], len(miss))
json.dump(res, open(out,'w'), ensure_ascii=False, separators=(',',':'))
