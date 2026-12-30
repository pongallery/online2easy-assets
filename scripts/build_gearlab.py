"""GearLab Studio static generator. Python standard library; no network requests."""
from pathlib import Path
from copy import deepcopy
from datetime import datetime
import json, hashlib, html, re, math, shutil, os, xml.etree.ElementTree as ET
from urllib.parse import urlparse
from itertools import combinations

VERSION='1.6.0'
BASE='https://pongallery.github.io/online2easy-assets/gearlab/'
BLOG='https://online2hobby.blogspot.com/'
FILES={'camera':'v1/data/cameras.json','lens':'v2/data/lenses.json',
       'cameraLab':'v2/data/camera-lab-tests.json','lensLab':'v2/data/lens-lab-tests.json',
       'features':'gearlab/finder-features.json','pairs':'gearlab/seo-pairs.json'}
FIELDS={'camera':[('year','ปีเปิดตัว'),('type','ชนิดกล้อง'),('sensor','เซนเซอร์'),('mp','ความละเอียด (MP)'),('mount','เมาท์')],
        'lens':[('mount','เมาท์'),('focal','ระยะโฟกัส'),('aperture','รูรับแสง'),('focus','ระบบโฟกัส')]}
METRICS=[('overall','คะแนนเซนเซอร์','คะแนน'),('color','Color depth','bits'),('dr','Dynamic range','EV'),('iso','Low-light ISO','ISO')]
FEATURES=[('peaking','Focus Peaking'),('evf','EVF'),('ibis','IBIS'),('video','วิดีโอ (ความละเอียดสูงสุด / fps)')]
SPEC=[('fps','ถ่ายต่อเนื่อง (fps)'),('af','จุด AF (จำนวนตามข้อมูลเดิม)'),('isoMin','ISO ต่ำสุด'),('isoMax','ISO ปกติสูงสุด'),('videoFps','Video fps ตามข้อมูลเดิม'),('coverage','Viewfinder coverage (%)')]
NS='http://www.sitemaps.org/schemas/sitemap/0.9'
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8');os.replace(tmp,p)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def name(x): return x['brand']+' '+x['model']
def slug(v): return re.sub(r'[^a-z0-9]+','-',v.lower()).strip('-')
def number(v): return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def known(v): return v is not None and v!='' and (not isinstance(v,str) or v.strip().lower() not in {'n/a','unknown','ไม่ทราบ','—'})
def https(v): return isinstance(v,str) and urlparse(v).scheme=='https' and bool(urlparse(v).netloc)
def e(v):return html.escape(str(v if known(v) else '-'),quote=True)
def modelpath(k,n):return f'models/{k}/{slug(n)}.html'
def pairpath(k,a,b):return f'compare/{"" if k=="camera" else "lens/"}{slug(a)}-vs-{slug(b)}.html'
def load(root):
    root=Path(root);return {k:read(root/p) for k,p in FILES.items()}
def data_index(d,k):return {name(x):x for x in d[k]['cameras' if k=='camera' else 'lenses']}
def sources(d,k,n):
    data=data_index(d,k)[n];lab=d[k+'Lab']['records'].get(n,{})
    s=[data.get('source'),lab.get('source'),lab.get('specSource')]
    if k=='camera':s.extend(x.get('source') for x in d['features']['records'].get(n,{}).values() if isinstance(x,dict))
    if k=='camera' and size_record(n,data):s.append(size_record(n,data)[2])
    return list(dict.fromkeys(v for v in s if https(v)))
def validation(d):
    errors=[];warnings=[]
    for k in FILES:
        if not isinstance(d.get(k),dict): errors.append(k+': ต้องเป็น JSON object')
        elif k!='pairs' and d[k].get('schemaVersion')!=1:errors.append(k+': schemaVersion ต้องเป็น 1')
    if errors:return errors,warnings
    indexes={}
    for k,lst in [('camera','cameras'),('lens','lenses')]:
        rows=d[k].get(lst)
        if not isinstance(rows,list):errors.append(k+': ไม่มีรายการ '+lst);continue
        seen=set();slugs=set();indexes[k]={}
        for i,row in enumerate(rows,1):
            tag=f'{k} #{i}'
            if not isinstance(row,dict) or not all(isinstance(row.get(x),str) and row[x].strip() for x in ('brand','model')):
                errors.append(tag+': ต้องมี brand และ model');continue
            n=name(row);s=slug(n);tag=n
            if n.casefold() in seen or not s or s in slugs:errors.append(tag+': ชื่อหรือ URL ซ้ำ')
            seen.add(n.casefold());slugs.add(s);indexes[k][n]=row
            try:articles(n,row);videos(n,row);field_check(row);lens_rating(row);validate160(row,k)
            except ValueError as ex:errors.append(str(ex))
            for key,_ in FIELDS[k]:
                if not known(row.get(key)):warnings.append(tag+': ขาด '+key)
            if k=='camera':
                try:
                    if not size_record(n,row):warnings.append(n+' ขาดขนาดตัวกล้องและเซนเซอร์')
                except ValueError as ex:errors.append(str(ex))
                for key in ('year','mp'):
                    v=row.get(key)
                    if v is not None and (not number(v) or v<=0 or (key=='year' and (int(v)!=v or not 1800<=v<=2100))):errors.append(tag+': '+key+' ไม่ถูกต้อง')
            if row.get('source') and not https(row['source']):errors.append(tag+': source ต้องเป็น HTTPS')
            if not row.get('source'):warnings.append(tag+': ไม่มีลิงก์สเปกผู้ผลิต/แหล่งข้อมูล')
    if len(indexes)!=2 or errors:return errors,warnings
    for k,kind in [('cameraLab','camera'),('lensLab','lens'),('features','camera')]:
        rows=d[k].get('records')
        if not isinstance(rows,dict):errors.append(k+': records ต้องเป็น object');continue
        for n,r in rows.items():
            if n not in indexes[kind]:errors.append(k+': ไม่พบรุ่น '+n)
            if not isinstance(r,dict):errors.append(k+': '+n+' ต้องเป็น object');continue
            if k=='features':
                for field,x in r.items():
                    if not isinstance(x,dict) or not https(x.get('source')):errors.append(n+' '+field+': ต้องมีลิงก์ HTTPS');continue
                    v=x.get('value')
                    if field in ('peaking','evf','ibis') and v not in (True,False,None):errors.append(n+' '+field+': ต้องเป็น true/false/null')
                    if field=='video' and v is not None and (not isinstance(v,dict) or not all(number(v.get(q)) and v[q]>0 for q in ('height','fps'))):errors.append(n+': video ต้องมี height/fps เป็นตัวเลขบวก')
            else:
                for key in ['source','specSource']:
                    if r.get(key) and not https(r[key]):errors.append(n+' '+key+': ต้องเป็น HTTPS')
                for section in ['lab','spec']:
                    if section in r and not isinstance(r[section],dict):errors.append(n+' '+section+': ต้องเป็น object')
                if isinstance(r.get('lab'),dict):
                    for field,v in r['lab'].items():
                        if v is not None and not number(v):errors.append(n+' lab.'+field+': ต้องเป็นตัวเลขหรือ null')
                    if r['lab'] and not https(r.get('source')):errors.append(n+': ผลทดสอบ ต้องมี source')
                if r.get('spec') and not https(r.get('specSource')):warnings.append(n+': สเปกผลทดสอบไม่มี specSource')
    if errors:return errors,warnings
    for k in ['camera','lens']:
        pairs=d['pairs'].get(k+'Pairs',[])
        if not isinstance(pairs,list):errors.append(k+'Pairs ต้องเป็น list');continue
        seen=set();paths=set()
        for p in pairs:
            if not isinstance(p,list) or len(p)!=2 or not all(isinstance(n,str) and n in indexes[k] for n in p) or p[0]==p[1]:
                errors.append(k+'Pairs: คู่ไม่ถูกต้อง '+str(p));continue
            key=tuple(sorted(p));path=pairpath(k,*p)
            if key in seen or path in paths:errors.append('คู่ซ้ำ: '+' vs '.join(p))
            seen.add(key);paths.add(path)
            ok,reason=eligible(d,k,*p)
            if not ok:errors.append('ยังเผยแพร่ไม่ได้: '+' vs '.join(p)+' — '+reason)
    return errors,warnings
def eligible(d,k,a,b):
    idx=data_index(d,k);x,y=idx[a],idx[b]
    count=sum(known(x.get(f)) and known(y.get(f)) for f,_ in FIELDS[k])
    if count<3:return False,'มีสเปกเทียบกันได้ไม่ถึง 3 ช่อง'
    if not sources(d,k,a) or not sources(d,k,b):return False,'แต่ละรุ่นต้องมีแหล่งข้อมูล HTTPS อย่างน้อยหนึ่งรายการ'
    return True,f'สเปกเทียบได้ {count} ช่อง และมีลิงก์ของทั้งสองรุ่น (ยังไม่ตรวจสอบแหล่งข้อมูลออนไลน์)'
def suggest(d,k='camera',limit=20):
    idx=data_index(d,k);used={tuple(sorted(p)) for p in d['pairs'].get(k+'Pairs',[])};lab=d[k+'Lab']['records'];scored=[]
    for a,b in combinations(sorted(idx),2):
        if (a,b) in used or not eligible(d,k,a,b)[0]:continue
        x,y=idx[a],idx[b];u,v=lab.get(a,{}).get('lab',{}),lab.get(b,{}).get('lab',{})
        common=sum(number(u.get(key)) and number(v.get(key)) for key in set(u)&set(v))
        score=common*10+2*(x['brand']==y['brand'])+2*(x.get('sensor')==y.get('sensor') if k=='camera' else x.get('mount')==y.get('mount'))
        scored.append((-score,a,b))
    return [[a,b] for _,a,b in sorted(scored)[:limit]]
def rel(from_page,to_page):
    import posixpath
    return posixpath.relpath(to_page,posixpath.dirname(from_page) or '.')
def link(p,to,label):return '<a href="'+e(rel(p,to))+'">'+e(label)+'</a>'
def src(u,label='แหล่งข้อมูล'):return '<a href="'+e(u)+'" rel="noopener noreferrer">'+e(label)+'</a>' if https(u) else '-'
def table(headers,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th scope="col">'+e(v)+'</th>' for v in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(('<th scope="row">'+v+'</th>') if i==0 else '<td>'+v+'</td>' for i,v in enumerate(row))+'</tr>' for row in rows)+'</tbody></table></div>'
def value(v):
    if isinstance(v,bool):return 'มี' if v else 'ไม่มี'
    if isinstance(v,dict):return f"{e(v.get('height'))}p / {e(v.get('fps'))} fps"
    return e(v)
def same_sensor_method(a,b):
    return all(https(r.get('source')) and (urlparse(r['source']).hostname or '').lower() in ('dxomark.com','www.dxomark.com') for r in (a,b))
def delta(x,y,unit=''):
    if not number(x) or not number(y):return '-'
    d=x-y
    return ('เท่ากัน' if abs(d)<1e-9 else ('+' if d>0 else '')+f'{d:.4f}'.rstrip('0').rstrip('.')+' '+unit)
def page(g,p,title,description,body):
    f=g/p;f.parent.mkdir(parents=True,exist_ok=True)
    canon=BASE+p
    nav=link(p,'index.html','GearLab')+' · '+link(p,PICK,'เลือกกล้องตามงาน')+' · '+link(p,'finder.html','Camera Finder')+' · '+link(p,'comparisons.html','เปรียบเทียบ')+' · <a href="'+BLOG+'">Online2Easy Blog</a>'
    f.write_text(f'<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | Online2Easy GearLab</title><meta name="description" content="{e(description)}"><link rel="canonical" href="{e(canon)}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description)}"><meta property="og:url" content="{e(canon)}"><meta property="og:type" content="website"><link rel="stylesheet" href="{e(rel(p,"style.css"))}"><link rel="stylesheet" href="{e(rel(p,"studio-comparison.css"))}"></head><body><nav>{nav}</nav><main><h1>{e(title)}</h1><p>{e(description)}</p>{body}</main><footer>Online2Easy GearLab · {link(p,"index.html","กลับสู่ฐานข้อมูล")}</footer></body></html>',encoding='utf-8')
def lab_section(d,k,n):
    r=d[k+'Lab']['records'].get(n,{})
    v=r.get('lab',{})
    if not v:return '<p>-</p>'
    metrics=METRICS if k=='camera' else [(key,key,'') for key in sorted(v)]
    return table(['ตัวชี้วัด','ค่า'],[[e(label),value(v.get(key))] for key,label,*_ in metrics])+'<p>'+src(r.get('source'))+'</p>'
def spec_sections(d,k,n):
    r=d[k+'Lab']['records'].get(n,{})
    body=''
    if r.get('spec'):
        body+='<h2>ข้อมูลสเปกเพิ่มเติม</h2>'+table(['สเปก','ค่า'],[[e(lbl),value(r['spec'].get(key))] for key,lbl in SPEC if key in r['spec']])+'<p>'+src(r.get('specSource'))+'</p>'
    if k=='camera':
        f=d['features']['records'].get(n,{})
        if f:body+='<h2>ฟีเจอร์จากแหล่งข้อมูล</h2>'+table(['ฟีเจอร์','ข้อมูล','อ้างอิง'],[[e(lbl),value(f.get(key,{}).get('value')),src(f.get(key,{}).get('source'))] for key,lbl in FEATURES])
    return body
def feature(f):
    if not known(f.get('value')):return '-'
    return value(f['value'])+(' · '+src(f['source'],'ที่มา') if https(f.get('source')) else '')
def discussion_ok(url):
    return isinstance(url,str) and bool(re.fullmatch(r'https://online2hobby\.blogspot\.com/\d{4}/\d{2}/[\w%.-]+\.html',url))
def graphics(d,a,b,la,lb,comparable):
    va,vb=la.get('lab',{}),lb.get('lab',{})
    style=d['pairs'].get('design','B')
    if style not in ('A','B','C'):style='B'
    def card(n,v,side):
        x=data_index(d,'camera')[n]
        return f'<div class="unit {side}"><strong>{e(n)}</strong><small>{e(x.get("sensor"))} · {e(x.get("mp"))} MP</small><b>{e(v.get("overall"))}</b><small>คะแนนเซนเซอร์</small></div>'
    lab='DXOMARK' if comparable else 'ผลทดสอบรายรุ่น'
    out=f'<section class="viz {style}"><div class="eyebrow">SENSOR TEST &nbsp; / &nbsp; {lab}</div><div class="duo">'+card(a,va,'left')+card(b,vb,'right')+'</div><div class="metrics">'
    for key,label,unit in METRICS[1:]:
        x,y=va.get(key),vb.get(key)
        ok=comparable and number(x) and number(y) and min(x,y)>=0
        m=max(x,y,1) if ok else 1
        note='-' if not ok else 'เท่ากัน' if x==y else e(data_index(d,'camera')[a if x>y else b]['model'])+' +'+f'{abs(x-y):.4f}'.rstrip('0').rstrip('.')+' '+unit
        def track(z,side):
            w=100*z/m if ok else 0
            return f'<div class="track {side}"><i style="width:{w:.3f}%"></i></div>'
        out+=f'<div class="metric"><div class="caption">{label} <small>({unit})</small></div><b class="x left">{e(x)}</b>'+track(x,'left')+track(y,'right')+f'<b class="y right">{e(y)}</b><span class="note">{note}</span></div>'
    out+='</div><small class="foot">ความยาวแถบเทียบกับค่าสูงสุดของแต่ละตัวชี้วัด · คะแนนเฉพาะเซนเซอร์</small></section>' if comparable else '</div><small class="foot">แสดงค่าแยกรุ่นเมื่อไม่มีผลทดสอบร่วมจาก DXOMARK</small></section>'
    return out.replace('ความยาวแถบเทียบกับค่าสูงสุดของแต่ละตัวชี้วัด','ผลต่างของค่าที่วัดได้') if style=='C' else out
CHARTCSS="""
.viz{--a:#61d9ff;--b:#ffb365;--line:#334054;--muted:#b4c2d4;--plate:#1b283b;--back:#101a2a;background:var(--back);color:#f5f8ff;padding:clamp(16px,3vw,32px);border-radius:20px;font:16px/1.5 Arial,'Noto Sans Thai',Tahoma,sans-serif;font-variant-numeric:tabular-nums;margin:18px 0 26px}
.viz .eyebrow{font:bold 12px Arial;letter-spacing:2px;text-align:center;color:var(--muted);margin-bottom:16px}
.viz small{color:var(--muted);display:block;font-size:14px}
.viz .left{color:var(--a)}.viz .right{color:var(--b)}
.viz .duo{display:grid;grid-template-columns:1fr 1fr;text-align:center;gap:14px;position:relative}
.unit{border-top:3px solid currentColor;background:var(--plate);padding:18px 8px;border-radius:10px;min-width:0;overflow-wrap:anywhere}
.unit strong{font-size:clamp(16px,2.5vw,24px);display:block}
.unit b{font:bold clamp(45px,6vw,76px)/1.15 Arial;letter-spacing:-2px;display:block;margin-top:6px}
.viz .caption small{display:inline;font-size:12px}.metrics{margin:20px 0 14px}
.metric{display:grid;align-items:center;gap:6px 12px;padding:12px 0;grid-template-columns:62px 1fr 1fr 62px;grid-template-areas:'cap cap cap cap' 'x l r y' 'n n n n';text-align:center;border-bottom:1px solid var(--line)}
.metric b{font-size:21px}.caption{grid-area:cap;font-weight:bold}.note{grid-area:n;font-size:14px;color:var(--muted)}.x{grid-area:x}.y{grid-area:y}.track.left{grid-area:l}.track.right{grid-area:r}
.track{background:var(--line);height:10px;border-radius:8px;overflow:hidden}.track i{display:block;height:100%;background:currentColor;border-radius:8px}.A .track.left i{margin-left:auto}
.viz .foot{font-size:13px;text-align:center}
.viz.B{--a:#5b3ac3;--b:#b64311;--muted:#5b5566;--line:#e5e1ed;--plate:white;--back:#f4f1fa;color:#251e39;border:1px solid var(--line)}
.B .unit{border:0;background:#e7e0ff;border-radius:16px}.B .unit.right{background:#ffe2d0}
.B .metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.B .metric{grid-template-areas:'cap cap' 'x l' 'y r' 'n n';grid-template-columns:50px 1fr;background:white;border-radius:14px;padding:18px 12px;gap:13px 8px;text-align:left}
.B .note{text-align:center;background:var(--back);border-radius:6px;padding:6px}.B .track{height:14px}
.B .unit b{background:white;border-radius:50%;display:grid;place-items:center;width:104px;aspect-ratio:1;margin:12px auto;font-size:46px;border:2px solid}
.viz.C{--a:#54e2b8;--b:#ffa1af;--plate:#152926;--line:#314641;--back:#0c1c1a;--muted:#bed0cb}
.C .unit{background:none;border-radius:0;border-top:0;border-bottom:2px solid;display:flex;flex-direction:column;align-items:center}
.C .metric{grid-template-columns:1fr 1.8fr 1fr;grid-template-areas:'x cap y' 'x n y';gap:1px;padding:18px 0}
.C .metric b{font-size:clamp(22px,3vw,32px)}.C .track{display:none}.C .note{font-weight:bold;color:white}.C .metric:nth-child(odd){background:var(--plate)}
.discussion{border:1px solid #8895a866;padding:18px;border-radius:16px;margin:22px 0}.discussion h2{margin:0}.discussion a,.discussion span{display:inline-block;background:#faad61;color:#23180e;padding:10px 16px;border-radius:9px;font-weight:bold;text-decoration:none}.discussion span{background:#8883;color:inherit}
@media(max-width:720px){.B .metrics{grid-template-columns:1fr}.B .metric{gap:4px 8px}.viz .duo{gap:8px}.unit strong{font-size:16px}.viz small{font-size:12px}.viz .metric{font-size:14px}.A .metric{grid-template-columns:44px 1fr 1fr 44px;column-gap:6px}.metric b{font-size:17px}.B .unit b{width:78px;font-size:35px}.C .caption small{display:block}.viz .foot{line-height:1.65}.C .unit{padding:8px 2px}}
"""

EXTRA={
 'Canon EOS 550D':dict(weight=530,width=128.8,height=97.5,screen='จอคงที่ 3 นิ้ว',burst=3.7,pixels=(5184,3456),ref='https://global.canon/en/c-museum/product/dslr804.html'),
 'Canon EOS 60D':dict(weight=755,width=144.5,height=105.8,screen='จอพับหมุน 3 นิ้ว',burst=5.3,pixels=(5184,3456),ref='https://global.canon/en/c-museum/product/dslr805.html',speedref='https://asia.canon/en/support/8202654000')}
SIZES={
 'Canon EOS 550D':((128.8,97.5),(22.3,14.9),EXTRA['Canon EOS 550D']['ref']),
 'Canon EOS 60D':((144.5,105.8),(22.3,14.9),EXTRA['Canon EOS 60D']['ref']),
 'Canon EOS 600D':((133.1,99.5),(22.3,14.9),'https://global.canon/en/c-museum/product/dslr806.html'),
 'Sony A6000':((120,66.9),(23.5,15.6),'https://www.sony.jp/ichigan/products/ILCE-6000/spec.html'),
 'Nikon D7000':((132,103),(23.6,15.6),'https://www.nikonusa.com/p/d7000/25468/overview')}
for model,w,h,sw,sh,code in [
 ('1000D',126.1,97.5,22.2,14.8,798),('40D',145.5,107.8,22.2,14.8,795),
 ('450D',128.8,97.5,22.2,14.8,797),('50D',145.5,107.8,22.3,14.9,799),
 ('5D Mark III',152,116.4,36,24,808),('700D',133.1,99.8,22.3,14.9,814),
 ('70D',139,104.3,22.5,15,816),('7D Mark II',148.6,112.4,22.4,15,819)]:
    SIZES['Canon EOS '+model]=((w,h),(sw,sh),f'https://global.canon/en/c-museum/product/dslr{code}.html')
for model,w,h,sw,sh in [('D300',147,114,23.6,15.8),('D3300',124,98,23.5,15.6),('D700',147,123,36,23.9),('D90',132,103,23.6,15.8)]:
    SIZES['Nikon '+model]=((w,h),(sw,sh),f'https://nij.nikon.com/products/lineup/slr/{model.lower()}/spec.html')
for model,w,h,code in [('1',141,104,'2003a/nr030624'),('330',140,87,'2006a/nr060126'),('410',129.5,91,'2007a/nr070305'),('420',129.5,91,'2008a/nr080305'),('500',129.5,94.5,'2005b/nr050927'),('510',136,91.5,'2007a/nr070305')]:
    SIZES['Olympus E-'+model]=((w,h),(17.4,13.1) if model=='1' else (17.3,13),f'https://www.olympus.co.jp/jp/news/{code}e{model}spj.html')
SIZES.update({'Pentax K-5':((131,97),(23.7,15.7),'https://www.ricoh-imaging.co.jp/english/products/k-5/spec.html'),
 'Pentax K10D':((141.5,101),(23.5,15.7),'https://www.ricoh-imaging.co.jp/english/products/digital/k10d/spec.html'),
 'Sony A6600':((120,66.9),(23.5,15.6),'https://www.sony.jp/ichigan/products/ILCE-6600/spec.html')})
def size_record(n,row):
    s=row.get('sizeMM')
    if s is None:return SIZES.get(n)
    if not isinstance(s,list) or len(s)!=5 or not all(number(z) and 0.01<=z<=5000 for z in s[:4]) or not https(s[4]):
        raise ValueError(n+' ต้องกรอกขนาด 4 ค่าเป็นมิลลิเมตร และ URL อ้างอิง HTTPS')
    return (tuple(s[:2]),tuple(s[2:4]),s[4])
def photo_path(k,n,ext):
    if ext not in ('jpg','png','webp'):raise ValueError('ชนิดไฟล์ไม่ถูกต้อง')
    return 'photos/'+k+'/'+slug(n)+'.'+ext
def put_photo(root,k,n,file):
    raw=Path(file).read_bytes()
    ext='jpg' if raw.startswith(b'\xff\xd8\xff') else 'png' if raw.startswith(b'\x89PNG\r\n\x1a\n') else 'webp' if raw[:4]==b'RIFF' and raw[8:12]==b'WEBP' else ''
    if not ext:raise ValueError('รองรับภาพ JPG / PNG / WebP')
    f=Path(root)/'gearlab'/photo_path(k,n,ext)
    f.parent.mkdir(parents=True,exist_ok=True)
    tmp=f.with_suffix('.part');tmp.write_bytes(raw);os.replace(tmp,f)
    return ext
REVIEW600=('รีวิว Canon 600D ในปี 2025 และข้อแตกต่างจาก 550D กับ 650D',BLOG+'2024/12/canon-600d-2025.html')
def articles(n,r):
    rows=r.get('gearArticles',[REVIEW600] if n in ('Canon EOS 600D','Canon EOS 550D') else [])
    if not isinstance(rows,list):raise ValueError('รายการบทความไม่ถูกต้อง')
    for record in rows:
        if not isinstance(record,(list,tuple)) or len(record)!=2 or not isinstance(record[0],str) or not record[0].strip() or not discussion_ok(record[1]):raise ValueError('บทความของ '+n+' ต้องมีชื่อและ URL โพสต์จาก Online2Easy')
    return [list(rec) for rec in rows]
def video_ok(url):
    return isinstance(url,str) and bool(re.fullmatch(r'https://www[.]youtube[.]com/watch[?]v=[a-zA-Z0-9_-]{11}',url))
def videos(n,r):
    rows=r.get('gearVideos',[])
    if not isinstance(rows,list) or any(not isinstance(rec,list) or len(rec)!=2 or not isinstance(rec[0],str) or not rec[0].strip() or not video_ok(rec[1]) for rec in rows):raise ValueError('ลิงก์วิดีโอไม่ถูกต้อง '+n)
    return [list(rec) for rec in rows]
def reading(rows):
    return reading_group(rows,articles,'อ่านต่อจากบล็อก Online2Easy')+reading_group(rows,videos,'วิดีโอที่เกี่ยวข้องบน YouTube')
def reading_group(rows,loader,heading):
    links={}
    for n,r in rows:
        for title,url in loader(n,r):
            if url not in links:links[url]=[title,[]]
            links[url][1].append(n)
    if not links:return ''
    return '<section class="story reading"><h2>'+heading+'</h2>'+''.join('<a href="'+e(url)+'"><small>'+e(' · '.join(models))+'</small><strong>'+e(title)+' ↗</strong></a>' for url,(title,models) in links.items())+'</section>'
CHARTCSS+=""".reading a{display:block;margin:12px 0;padding:16px 20px;border:1px solid #8899aa55;background:#e5831710;border-radius:12px;text-decoration:none;overflow-wrap:anywhere}.reading a:hover strong,.reading a:focus strong{text-decoration:underline}.reading small{margin-bottom:5px}"""

def photos(k,p,rows):
    figures=[]
    for n,r in rows:
        if not r.get('gearPhoto'):continue
        file=photo_path(k,n,r['gearPhoto'])
        figures.append(f'<figure><img src="{e(rel(p,file))}" alt="{e(n)}" decoding="async"><figcaption>{e(n)}</figcaption></figure>')
    return '<div class="gear-photos">'+''.join(figures)+'</div>' if figures else ''
CHARTCSS+=""".gear-photos{display:flex;justify-content:center;gap:10px;margin:18px 0}.gear-photos figure{margin:0;flex:1;max-width:490px;min-width:0;text-align:center;font-weight:bold}.gear-photos img{width:100%;height:clamp(110px,25vw,280px);object-fit:contain;border-radius:14px}.gear-photos figcaption{overflow-wrap:anywhere}"""
def dimensions(a,b,idx=None):
    idx=idx or {}
    data=[size_record(n,idx.get(n,{})) for n in (a,b)]
    if not all(data):return ''
    def plot(i,title):
        (w1,h1),(w2,h2)=[r[i] for r in data]
        mw,mh=max(w1,w2),max(h1,h2)
        charts=''
        for n,(w,h) in zip([a,b],[(w1,h1),(w2,h2)]):
            charts+=f'<div class="size-item"><div class="dim-frame" style="aspect-ratio:{mw}/{mh}"><div style="width:{100*w/mw:.5f}%;height:{100*h/mh:.5f}%"></div></div><strong>{e(n)}</strong><span>{w:g} × {h:g} มม.</span></div>'
        if i==1:
            areas=[w1*h1,w2*h2]
            note='เซนเซอร์ทั้งสองรุ่นมีขนาดเท่ากันตามสเปก' if areas[0]==areas[1] else f'เซนเซอร์ของ {e(a if areas[0]>areas[1] else b)} มีพื้นที่มากกว่าอีกเครื่องประมาณ {(max(areas)/min(areas)-1)*100:.1f}%'
        else:
            note=f'ความกว้างต่างกัน {abs(w1-w2):.1f} มม. ความสูงต่างกัน {abs(h1-h2):.1f} มม.'
        return f'<div class="size-plot"><h3>{title}</h3><div class="size-grid">{charts}</div><p>{note}</p></div>'
    return '<section class="story sizes"><h2>เทียบขนาดตามสัดส่วน</h2><div class="twocol">'+plot(0,'กรอบตัวกล้องด้านหน้า')+plot(1,'พื้นที่รับภาพของเซนเซอร์')+'</div><small>กว้าง × สูง • กรอบแต่ละคู่ใช้สเกลเดียวกัน ภาพเซนเซอร์ขยายแยกจากตัวกล้อง พื้นที่เซนเซอร์เพียงอย่างเดียวใช้ตัดสินคุณภาพภาพไม่ได้</small><div class="refs">ข้อมูลจากผู้ผลิต &nbsp; '+src(data[0][2],a)+' · '+src(data[1][2],b)+'</div></section>'
CHARTCSS+="""
.size-plot{border:1px solid #8192a553;border-radius:16px;padding:16px;min-width:0;background:#8899aa09}
.size-plot h3{font-size:17px;margin:0 0 16px}
.size-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;text-align:center}
.size-item{color:#165783;font-size:14px;line-height:1.6;overflow-wrap:anywhere}
.size-item+ .size-item{color:#ad480d}.size-item span{display:block;font-variant-numeric:tabular-nums}
.dim-frame{display:flex;align-items:flex-end;justify-content:center;margin-bottom:12px;width:100%;background-image:linear-gradient(#8b9db524 1px,transparent 1px),linear-gradient(90deg,#8b9db524 1px,transparent 1px);background-size:12px 12px}
.dim-frame>div{border:2px solid currentColor;background:linear-gradient(145deg,#348cca49,#348cca12);border-radius:8px}
.size-item+.size-item .dim-frame>div{background:linear-gradient(145deg,#f08c4149,#f08c4112)}
.size-plot+.size-plot .dim-frame>div{border-radius:1px;outline:1px solid currentColor;outline-offset:-6px}
.size-plot p{font-size:15px;margin:14px 0 0;line-height:1.65}.sizes small{margin:12px 0}
@media(prefers-color-scheme:dark){.size-item{color:#9ed4ff}.size-item+.size-item{color:#ffb782}}
@media(max-width:420px){.size-plot{padding:12px}.size-grid{gap:8px}.size-item{font-size:13px}}
"""

def story(d,a,b,la,lb):
    idx=data_index(d,'camera');x,y=idx[a],idx[b]
    u,v=EXTRA.get(a,{}),EXTRA.get(b,{})
    A,B=e(x['model']),e(y['model'])
    def section(title,txt,more=''):
        return '<section class="story"><h2>'+title+'</h2><p>'+txt+'</p>'+more+'</section>' if txt else ''
    def phrase(t,i,j,unit=''):
        if not (known(i) and known(j)):return ''
        if i==j:return f'ทั้งสองรุ่น{t} {e(i)}{unit}'
        return f'{A} {t} {e(i)}{unit} ส่วน {B} {t} {e(j)}{unit}'
    def join(*parts):return ' '.join(p for p in parts if p)
    family=join(phrase('เป็นกล้อง',x.get('type'),y.get('type')),phrase('เปิดตัวในปี',x.get('year'),y.get('year')))
    basic=join(phrase('ใช้เซนเซอร์',x.get('sensor'),y.get('sensor')),phrase('มีความละเอียด',x.get('mp'),y.get('mp'),' MP'))
    basic=basic.replace(' ทั้งสองรุ่นมีความละเอียด',' ความละเอียด')
    if x.get('mount') and x.get('mount')==y.get('mount'):basic+=(' และใช้เมาท์ ' if basic else 'ทั้งสองรุ่นใช้เมาท์ ')+e(x['mount'])+' เหมือนกัน'
    intro=join(family,basic)
    sa,sb=la.get('spec',{}),lb.get('spec',{})
    if u and v:
        light,heavy=(A,B) if u['weight']<v['weight'] else (B,A)
        diff=abs(u['weight']-v['weight'])
        intro=f'ถ้าเน้นเดินถ่ายภาพ <strong>{light} เบากว่า {diff} กรัม</strong> ส่วน <strong>{heavy} มีจอพับหมุนและถ่ายต่อเนื่องได้เร็วกว่า</strong> จึงได้เปรียบเวลาถ่ายมุมต่ำหรือจับจังหวะการเคลื่อนไหว'
    out=section('เลือกตัวไหนดี',intro) if u and v else section('ภาพรวมของทั้งสองรุ่น',intro)
    out+=dimensions(a,b,idx)
    if u and v:
        def bars(key,label,unit):
            m=max(u[key],v[key])
            return '<div class="mini"><strong>'+label+'</strong>'+''.join(f'<div class="barline"><span>{n}</span><div><i style="width:{r[key]/m*100:.2f}%"></i></div><b>{r[key]} {unit}</b></div>' for n,r in [(A,u),(B,v)])+'</div>'
        out+=section('ขนาดและน้ำหนัก',f'{light} มีตัวกล้องแคบกว่า {abs(u["width"]-v["width"]):.1f} มม. และเตี้ยกว่า {abs(u["height"]-v["height"]):.1f} มม. เมื่อติดเลนส์ตัวเดียวกัน ชุดของ {light} จะยังเบากว่าประมาณ {diff} กรัม เวลาจัดกระเป๋าให้เผื่อพื้นที่สำหรับเลนส์และอุปกรณ์เสริมด้วย','<div class="twocol">'+bars('weight','น้ำหนักตามมาตรฐาน CIPA','ก.')+bars('width','ความกว้างตัวกล้อง','มม.')+'</div>')
        out+=section('หน้าจอและการจัดภาพ',f'{A} ใช้{u["screen"]} ส่วน {B} ใช้{v["screen"]} หากยกกล้องเหนือศีรษะหรือตั้งกล้องใกล้พื้น จอของ {heavy} ปรับให้มองเห็นภาพได้โดยไม่ต้องก้มลงไปอยู่หลังกล้อง')
        out+=section('การถ่ายภาพต่อเนื่อง',f'{heavy} ถ่ายต่อเนื่องได้สูงสุดประมาณ 5.3 ภาพต่อวินาที เทียบกับ 3.7 ภาพต่อวินาทีของ {light} เมื่อถ่ายกีฬา {heavy} จึงเก็บจังหวะได้ถี่กว่า แต่จำนวนภาพที่คมชัดยังขึ้นกับการโฟกัสและความเร็วชัตเตอร์')
    else:
        if all(number(s.get('fps')) for s in (sa,sb)):
            out+=section('ถ่ายภาพเคลื่อนไหว',phrase('ถ่ายต่อเนื่องได้',sa['fps'],sb['fps'],' ภาพต่อวินาที')+' หากถ่ายกีฬา ควรพิจารณาการติดตามโฟกัสและจำนวนภาพที่ถ่ายได้ต่อเนื่องร่วมด้วย')
    va,vb=la.get('lab',{}),lb.get('lab',{})
    notes=[]
    if u and v:notes.append(basic)
    if same_sensor_method(la,lb):
        for key,label,unit in [('dr','ช่วงรับแสง',' EV'),('color','ความลึกสี',' bits'),('iso','ค่า Low-light ISO','')]:
            r,s=va.get(key),vb.get(key)
            if not(number(r) and number(s)):continue
            if r==s:notes.append(f'{label}เท่ากันที่ {r}{unit}')
            else:notes.append(f'{A if r>s else B} มี{label} สูงกว่า {abs(r-s):g}{unit}')
        if notes and number(va.get('iso')) and number(vb.get('iso')):notes.append('ค่า Low-light ISO เป็นผลวัดเซนเซอร์ ใช้เทียบภายใต้เกณฑ์ทดสอบเดียวกัน ไม่ใช่ค่า ISO ที่แนะนำให้ตั้งตอนถ่ายจริง')
    out+=section('เซนเซอร์และการถ่ายในที่แสงน้อย',' '.join(notes))
    fa,fb=[d['features']['records'].get(n,{}) for n in (a,b)]
    video=[r.get('video',{}).get('value') for r in (fa,fb)]
    if all(isinstance(z,dict) for z in video):
        txt=phrase('บันทึกวิดีโอได้ที่',*[f"{z['height']}p / {z['fps']} fps" for z in video])
        out+=section('วิดีโอ',txt+' ตัวเลขนี้บอกความละเอียดและอัตราเฟรม หากต้องการถ่ายงานบนเวที ควรดูตัวอย่างการติดตามโฟกัสและสัญญาณรบกวนในแสงน้อยประกอบด้วย')
    if u and v:
        def size(r,ppi):return ' × '.join(f'{n*2.54/ppi:.1f}' for n in r['pixels'])+' ซม.'
        out+=section('พิมพ์ภาพได้ใหญ่แค่ไหน',f'ไฟล์เต็มของทั้งสองรุ่นมีขนาด 5,184 × 3,456 พิกเซล หากไม่ครอปหรือเพิ่มพิกเซล จะพิมพ์ได้ขนาดเดียวกันที่ความละเอียดต่อไปนี้',table(['ความละเอียด',A,B],[[f'{ppi} PPI',size(u,ppi),size(v,ppi)] for ppi in (300,150,100)]))
        out+='<p class="refs">สเปกจาก Canon &nbsp; '+src(u['ref'],a)+' · '+src(v['ref'],b)+' · '+src(u.get('speedref') or v['speedref'],'ความเร็วถ่ายต่อเนื่อง 60D')+'</p>'
    return out
CHARTCSS+="""
body{font-family:"Noto Looped Thai",Tahoma,sans-serif;line-height:1.8}
h1,h2,nav,.viz,.mini{font-family:Arial,"Noto Sans Thai",Tahoma,sans-serif}
main>h1{font-size:clamp(24px,3.7vw,39px);margin:0 0 12px;letter-spacing:-.5px}
nav{font-size:14px;gap:10px;border-bottom:1px solid #8996a640}
nav a:first-child{font-weight:bold;text-decoration:none;border-left:5px solid #ec771f;padding-left:10px}
.viz.B{--a:#154e79;--b:#ab4409;--muted:#48596a;--line:#d9e1e8;--plate:white;--back:#f0f3f6;color:#152b40;padding:clamp(12px,2.2vw,24px)}
.B .unit{background:#dceaf5}.B .unit.right{background:#ffe6d3}
.B .unit b{box-shadow:0 0 0 5px #ffffff64;margin:16px auto}
.B .track.right i,.barline:last-child i{background:#df641d}
.B .track.left i,.barline i{background:#22628e}
.B .note{font-weight:bold;color:inherit}.B .metric{min-width:0}
.story h2,main>h2{font-size:clamp(19px,2.1vw,24px);line-height:1.45;border-left:4px solid #e97424;padding-left:12px;margin:0 0 8px}
.story{padding:21px 0;border-top:1px solid #8996a640}.story p{font-size:17px;margin:0;line-height:1.9}
.viz+.story{border:0;padding-top:0}.twocol{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:15px}
.mini{border:1px solid #8996a650;border-radius:12px;padding:16px;font-size:15px}
.barline{display:grid;grid-template-columns:80px 1fr 84px;align-items:center;gap:8px;margin-top:10px}
.barline b{text-align:right}.barline div{background:#8996a635;border-radius:8px}.barline i{display:block;height:10px;border-radius:8px}
.refs,.sources{font-size:14px}.scroll{margin-bottom:16px}details{margin:20px 0;padding:16px;border:1px solid #8996a650;border-radius:12px}summary{cursor:pointer;font-weight:bold}details h2{font-size:20px}
@media(prefers-color-scheme:dark){.viz.B{--a:#96cdff;--b:#ffb67e;--muted:#b9c6d1;--line:#37414b;--back:#1c2229;color:#f5f6f7}.B .unit{background:#19334b}.B .unit.right{background:#452d20}.B .unit b{background:#161d24;box-shadow:0 0 0 5px #ffffff0c}.B .metric{background:#272f38}.B .track.left i,.barline i{background:#79b7e4}.B .track.right i,.barline:last-child i{background:#ff9b55}}
@media(max-width:760px){.twocol{grid-template-columns:1fr}main{padding:12px}.story p{font-size:16px}.B .unit b{width:70px}.B .unit strong{font-size:15px}.B .metric{padding:12px}.barline{grid-template-columns:70px 1fr 78px}.mini{padding:10px}nav{font-size:13px;gap:6px;padding:12px}.B .unit{display:flex;flex-direction:column;align-items:center}.B .unit strong{min-height:3em}.B .unit small:first-of-type{min-height:3em}}
"""

# Fixed, transparent editorial reference scales. No pair-dependent normalization.
BURST={
'Canon EOS 550D':(3.7,EXTRA['Canon EOS 550D']['ref']),
'Canon EOS 60D':(5.3,EXTRA['Canon EOS 60D']['speedref']),
'Canon EOS 70D':(7,SIZES['Canon EOS 70D'][2]),
'Sony A6600':(11,SIZES['Sony A6600'][2]),
'Pentax K-5':(7,SIZES['Pentax K-5'][2]),
'Nikon D7000':(6,'https://nij.nikon.com/products/lineup/slr/d7000/spec.html'),
'Nikon D3300':(5,SIZES['Nikon D3300'][2])}
GRADE_ROWS=[('still','ภาพนิ่ง · เซนเซอร์'),('movie','โหมดวิดีโอ'),('burst','ความเร็วถ่ายต่อเนื่อง'),('portrait','บุคคล · สีและช่วงรับแสง'),('landscape','วิว · ช่วงรับแสงและสี'),('night','แสงน้อย · เซนเซอร์'),('manual','ตัวช่วยเลนส์มือหมุน'),('sports','กีฬา · ถ่ายรัวและ AF')]
INPUTS=[('rate','Bitrate (Mbps)',0.01,100000),('hit','AF เข้าเป้า (%)',0,100),('stops','กันสั่นที่วัดได้ (สต็อป)',0,20),('iso12','ภาพใช้ได้ที่ ISO 12000 (%)',0,100)]
def field_check(r):
    f=r.get('gearTest',{})
    if not isinstance(f,dict):raise ValueError('ข้อมูลทดสอบไม่ถูกต้อง')
    if not f:return
    for key,label,low,high in INPUTS:
        if key in f and not(number(f[key]) and low<=f[key]<=high):raise ValueError(label+' อยู่นอกช่วง')
    if not https(f.get('url')) or not isinstance(f.get('method'),str) or not f['method'].strip():raise ValueError('กรอกเงื่อนไขการทดสอบและ URL หลักฐาน HTTPS')
    if 'rate' in f and not str(f.get('mode') or '').strip():raise ValueError('กรอกโหมดวิดีโอและ codec ของ Bitrate')
def assess(d,n):
    r=data_index(d,'camera')[n];lab=d['cameraLab']['records'].get(n,{})
    f=d['features']['records'].get(n,{});test=r.get('gearTest',{})
    spec=lab.get('spec',{});vals=lab.get('lab',{}) if same_sensor_method(lab,lab) else {}
    def scale(v,low,high,log=False):
        if not number(v) or v<=0:return None
        if log:v=math.log2(v)
        return max(0,min(100,100*(v-low)/(high-low)))
    def mix(*pairs):
        if all(v is not None for v,w in pairs):return sum(v*w for v,w in pairs)/100
    dr=scale(vals.get('dr'),8,15);color=scale(vals.get('color'),16,26);iso=scale(vals.get('iso'),7,12,True)
    fps,ref=BURST.get(n,(None,None))
    profile=r.get('profile107',{})
    if number(profile.get('burst')) and https(profile.get('ref')):fps,ref=profile['burst'],profile['ref']
    if number(spec.get('fps')) and spec['fps']>0 and https(lab.get('specSource')):fps,ref=spec['fps'],lab['specSource']
    vid=f.get('video',{});mode=vid.get('value') or {}
    def flag(key):
        val=f.get(key,{}).get('value')
        if type(val) is bool and https(f[key].get('source')):return 100 if val else 0
    still=mix((dr,40),(color,30),(iso,30))
    movie=mix((scale(mode.get('height'),0,2160),65),(scale(mode.get('fps'),0,60),35)) if https(vid.get('source')) else None
    burst=scale(fps,0,12)
    scores=dict(still=still,movie=movie,burst=burst,portrait=mix((color,70),(dr,30)),landscape=mix((dr,75),(color,25)),night=iso,
        manual=mix((flag('peaking'),50),(flag('evf'),25),(flag('ibis'),25)),sports=mix((burst,40),(test.get('hit'),60)),
        total=mix((still,50),(movie,25),(burst,25)))
    return scores,fps,ref,test
def score_text(v):return '-' if v is None else f'{v:.1f}'
def score_panel(d,a,b):
    names=[a,b];data=[assess(d,n) for n in names];s,t=[r[0] for r in data]
    tests=[r[3] for r in data]
    common=all(z.get('method') for z in tests) and tests[0]['method'].strip()==tests[1]['method'].strip()
    if not any(number(val) for entry in (s,t) for val in entry.values()) and not any(tests):return ''
    parts=[];missing=[]
    for i,(n,(scores,fps,ref,test)) in enumerate(zip(names,data)):
        absent=[label for key,label in GRADE_ROWS[:3] if scores[key] is None]
        if absent:missing.append(e(n)+' ขาด '+', '.join(absent))
        parts.append('<div><strong>'+e(n)+'</strong><b>'+score_text(scores['total'])+'</b><small>มีข้อมูล '+str(3-len(absent))+' จาก 3 หมวด</small></div>')
    out='<section class="ratings"><h2>คะแนนประเมิน Online2Easy</h2><p>เต็ม 100 · ภาพนิ่ง 50% · โหมดวิดีโอ 25% · ความเร็วถ่ายต่อเนื่อง 25%</p>'
    if any(v['total'] is not None for v in (s,t)):out+='<div class="totals">'+''.join(parts)+'</div>'
    if missing:out+='<small>ยังไม่รวมคะแนนเมื่อข้อมูลไม่ครบ • '+' / '.join(missing)+'</small>'
    lines=[];advice=[]
    for key,label in GRADE_ROWS:
        x,y=s[key],t[key]
        if x is None and y is None:continue
        if key=='sports' and x is not None and y is not None and not common:continue
        def bar(v):
            if v is None:return '-'
            return '<span>'+score_text(v)+'</span><i style="width:'+score_text(v)+'%"></i>'
        lines.append('<div class="rating-row"><div>'+bar(x)+'</div><strong>'+label+'</strong><div>'+bar(y)+'</div></div>')
        if key in ('still','movie','burst','manual','sports') and x is not None and y is not None:
            gap=round(abs(x-y),1)
            if gap>=1:advice.append((gap,e(a if x>y else b),label))
    if s['sports'] is not None and t['sports'] is not None and not common:out+='<p>วิธีทดสอบ AF ต่างกัน จึงงดเทียบคะแนนกีฬา</p>'
    if lines:
        out+='<div class="rating-row legend"><div>'+e(a)+'</div><strong>คะแนนรายด้าน</strong><div>'+e(b)+'</div></div>'+''.join(lines)
    if advice:
        out+='<h3>จุดต่างที่ช่วยเลือก</h3><ul>'+''.join('<li>'+n+' ได้คะแนนด้าน'+label+' สูงกว่า '+f'{gap:.1f}'+' คะแนน</li>' for gap,n,label in sorted(advice,reverse=True)[:3])+'</ul>'
    elif s['total'] is not None and t['total'] is not None:out+='<p>คะแนนสามหมวดหลักใกล้กัน ลองเทียบน้ำหนัก หน้าจอ และเลนส์ที่มีอยู่ก่อนตัดสินใจ</p>'
    out+='<p class="caution">คะแนนวิดีโอดูเฉพาะความละเอียดและเฟรมเรต ส่วนความเร็วถ่ายต่อเนื่องไม่บอกความแม่นยำของ AF ควรดูผลทดสอบและเลนส์ที่ใช้ประกอบ</p>'
    out+='<details><summary>ดูสูตรและแหล่งข้อมูล</summary><p>เกณฑ์ทดลอง GearLab 1.0.6 ให้คะแนนแต่ละค่าจาก 0 ถึง 100 แบบเส้นตรงในช่วงที่กำหนด ค่าต่ำหรือสูงเกินช่วงใช้ 0 หรือ 100 คำนวณก่อนปัดเศษ ข้อมูลที่ขาดใช้ - และไม่เฉลี่ยทดแทน</p><ul><li>ใช้ข้อมูลเซนเซอร์เดิมที่อ้าง DXOMARK เท่านั้น ช่วงรับแสง 8–15 EV ความลึกสี 16–26 bits และ Low-light ISO 128–4096 ตามจำนวนสต็อป (log₂)</li><li>ภาพนิ่ง = ช่วงรับแสง 40% + สี 30% + แสงน้อย 30% ส่วนบุคคลใช้สี 70% และช่วงรับแสง 30% ส่วนวิวใช้ช่วงรับแสง 75% และสี 25%</li><li>วิดีโอ = ความสูงภาพ 0–2160p 65% + เฟรมเรตในโหมดนั้น 0–60 fps 35% ถ่ายรัวใช้ 0–12 ภาพ/วินาที</li><li>เลนส์มือหมุน = Peaking 50% + EVF 25% + IBIS 25% นับเฉพาะฟีเจอร์ที่ยืนยันว่ามีหรือไม่มี ไม่ประเมินความเข้ากันได้ของเมาท์</li><li>กีฬา = ความเร็วถ่ายต่อเนื่อง 40% + อัตรา AF เข้าเป้า 60% หากทั้งสองมีผลทดสอบแต่ระบุวิธีต่างกันจะไม่แสดงคะแนนกีฬาคู่นี้</li><li>คะแนนรวมใช้เฉพาะสามหมวดแรก เกณฑ์และน้ำหนักเป็นสมมติฐานของเว็บไซต์ ไม่ใช่คะแนนจากผู้ผลิต</li></ul>'
    for n,(_,fps,ref,test) in zip(names,data):
        lab=d['cameraLab']['records'].get(n,{});feat=d['features']['records'].get(n,{})
        links=[src(ref,f'{fps:g} ภาพ/วินาที')] if fps else []
        if same_sensor_method(lab,lab):links.append(src(lab['source'],'เซนเซอร์'))
        if https(feat.get('video',{}).get('source')):links.append(src(feat['video']['source'],'วิดีโอ'))
        if links:out+='<p>'+e(n)+' · '+' · '.join(links)+'</p>'
    out+='</details>'
    if any(tests):
        out+='<h3>ผลทดสอบที่บันทึกเพิ่มเติม</h3>'
        for n,z in zip(names,tests):
            if not z:continue
            out+='<div class="test-card"><strong>'+e(n)+'</strong><p>'+e(z['method'])+'</p>'+''.join('<div>'+label+' · '+e(z[key])+(' / '+e(z['mode']) if key=='rate' else '')+'</div>' for key,label,*_ in INPUTS if key in z)+src(z['url'],'หลักฐานการทดสอบ')+'</div>'
    return out+'</section>'
CHARTCSS+="""
.ratings{--one:#135580;--two:#aa480b;margin:20px 0 26px;padding:clamp(12px,2.5vw,26px);border:1px solid #8795a74d;border-radius:18px;background:#8698a90a}
.ratings h2,.ratings p{margin:0 0 10px}.ratings .caution{font-size:14px;margin-top:15px}.totals,.rating-row{display:grid;gap:10px;align-items:stretch;grid-template-columns:repeat(2,minmax(0,1fr));text-align:center;margin:12px 0}
.totals>div{background:#deedf8;border-radius:12px;padding:16px 4px;display:flex;flex-direction:column;justify-content:space-between}
.totals>div:last-child{background:#ffe6d3}.totals b{display:block;font:bold clamp(34px,6vw,62px)/1.25 Arial;letter-spacing:-1px}
.totals>div:first-child,.rating-row>div:first-child{color:var(--one)}.totals>div:last-child,.rating-row>div:last-child{color:var(--two)}
.rating-row{grid-template-columns:1fr 1.2fr 1fr;align-items:center;border-bottom:1px solid #8899aa40;margin:0;padding:10px 0;font-size:15px;font-variant-numeric:tabular-nums}
.rating-row div,.totals>div{overflow-wrap:anywhere;font-weight:bold}.rating-row i{display:block;background:currentColor;height:7px;border-radius:5px;margin-top:5px}.rating-row div:first-child i{margin-left:auto}
.ratings small{font-weight:400}.ratings details{margin-bottom:0}.test-card{border-top:1px solid #8996a659;padding:12px;overflow-wrap:anywhere}
@media(prefers-color-scheme:dark){.ratings{--one:#93cfff;--two:#ffb477}.totals>div{background:#19334b}.totals>div:last-child{background:#452d20}}
@media(max-width:550px){.rating-row{font-size:13px;gap:6px}.totals strong{font-size:14px}.totals small{font-size:12px}.ratings details{padding:10px}.ratings ul{padding-left:20px}}
"""

def profile_table(d,names):
    ps=[data_index(d,'camera')[n].get('profile107',{}) for n in names]
    if not any(ps):return ''
    def basics(n,p):
        if p:return p
        lab=d['cameraLab']['records'].get(n,{})
        s=lab.get('spec',{}) if https(lab.get('specSource')) else {}
        video=d['features']['records'].get(n,{}).get('video',{})
        _,fps,ref,_=assess(d,n)
        return dict(iso=f"{s['isoMin']}–{s['isoMax']}" if s.get('isoMin') and s.get('isoMax') else None,
          focus=f"{s['af']} จุดตามสเปกเดิม" if s.get('af') else None,drive=f'สูงสุด {fps:g} fps' if fps else None,
          modes=video.get('value'),ref=lab.get('specSource') or ref,other=video.get('source'))
    rows=[basics(n,p) for n,p in zip(names,ps)]
    fields=[('iso','ISO ภาพนิ่งปกติ'),('focus','ระบบโฟกัส'),('drive','ถ่ายต่อเนื่อง'),('modes','โหมดวิดีโอ'),('rate','บิตเรตโดยประมาณ (Mbps)')]
    data=[[label]+[value(r.get(k)) for r in rows] for k,label in fields]
    data.append(['อ้างอิง']+[' · '.join(src(u,'ข้อมูล '+str(i+1)) for i,u in enumerate(dict.fromkeys(u for u in (r.get('ref'),r.get('other')) if https(u)))) or '-' for r in rows])
    return '<section class="story"><h2>ISO โฟกัส และวิดีโอ</h2>'+table(['รายการ']+list(names),data)+'<small>ค่าตามสเปกผู้ผลิต • ดูเฟรมเรตและโหมดบันทึกคู่กับบิตเรต จำนวนจุดกับจำนวนพื้นที่ AF ใช้เกณฑ์ต่างกัน</small></section>'
def choices(d,names):
    notes=[]
    for n in names:
        row=data_index(d,'camera')[n];p=row.get('profile107',{})
        note=p.get('reason')
        if not note:
            _,fps,_,_=assess(d,n)
            note=f"หากมีเลนส์ {row['mount']} อยู่แล้ว ให้ตรวจรุ่นเลนส์ที่รองรับก่อนเลือกบอดี้" if row.get('mount') else ''
            if fps:note+=f' รุ่นนี้ถ่ายต่อเนื่องได้สูงสุดประมาณ {fps:g} ภาพต่อวินาที ควรลองโฟกัสติดตามในงานจริง'
        if note:notes.append('<div class="mini"><strong>'+e(n)+'</strong><p>'+e(note)+'</p></div>')
    return '<section class="story"><h2>เหตุผลที่ควรเลือกแต่ละรุ่น</h2><div class="twocol">'+''.join(notes)+'</div></section>' if notes else ''
LENS_FIELDS=[('body','กล้องและโหมดเซนเซอร์'),('focal','ระยะโฟกัส (mm)'),('aperture','รูรับแสง (เลข f)'),('method','วิธีวัด / ระยะทดสอบ / การแปลงไฟล์'),('height','ความสูงภาพ (px)'),('center','MTF50 กลางภาพ (LW/PH)'),('edge','MTF50 ขอบเฉลี่ย 4 ด้าน (LW/PH)'),('url','URL หลักฐาน HTTPS')]
def lens_rating(r):
    t=r.get('optical107')
    if t is None:return None
    if not isinstance(t,dict) or not https(t.get('url')):raise ValueError('ต้องใช้ URL ผลทดสอบเลนส์ HTTPS')
    for key,label in LENS_FIELDS:
        if key in ('body','method','url'):
            if not isinstance(t.get(key),str) or not t[key].strip():raise ValueError(label)
        elif not number(t.get(key)) or t[key]<=0:raise ValueError(label+' ต้องเป็นเลขบวก')
    if t['height']!=int(t['height']):raise ValueError('ความสูงภาพต้องเป็นจำนวนเต็ม')
    return 100*(.6*min(t['center']/t['height'],1)+.4*min(t['edge']/t['height'],1))
def optics(names,records):
    tests=[r.get('optical107',{}) for r in records];pts=[lens_rating(r) for r in records]
    comparable=all(tests) and all(len({t[k] for t in tests})==1 for k in ('body','focal','aperture','height','method'))
    out='<section class="story"><h2>ความคมของเลนส์และกล้องที่ใช้ทดสอบ</h2>'
    if not any(tests):return out+'<p>ยังไม่มีผล MTF50 พร้อมเงื่อนไขทดสอบ จึงเว้นคะแนนความคมไว้</p></section>'
    if not comparable:out+='<p>ข้อมูลไม่ครบหรือเงื่อนไขต่างกัน จึงแสดงเฉพาะค่าที่บันทึกไว้และงดเทียบคะแนน</p>'
    data=[[label]+[src(t.get(key),'ที่มา') if key=='url' else e(t.get(key)) for t in tests] for key,label in LENS_FIELDS]
    if comparable:data.insert(0,['ดัชนีความคม / 100']+[score_text(v) for v in pts])
    return out+table(['รายการ']+list(names),data)+'<small>สูตรทดลอง MTF50 กลางภาพ 60% และขอบเฉลี่ย 40% แต่ละค่าหารด้วยความสูงภาพและจำกัดที่ 1 ก่อนคิดเป็นร้อยละ ใช้เฉพาะ LW/PH ผลขึ้นกับกล้องและการประมวลผล ไม่รวมโบเก้ สี หรือ AF</small></section>'

USES=[
 ('กลางคืนและงานเวที',{'night':70,'burst':30},'ลองถ่ายนักแสดงที่กำลังเคลื่อนไหวด้วยความเร็วชัตเตอร์เดียวกัน แล้วดูทั้งนอยส์และจำนวนภาพที่เข้าโฟกัส ความเร็วถ่ายรัวสูงสุดอาจล็อกโฟกัสไว้ที่ภาพแรก'),
 ('วิดีโอและ YouTube',{'height':65,'fps':35},'ถ้าถ่ายตัวเอง ให้ลองระยะเลนส์หลังครอปและการติดตามใบหน้า คะแนนนี้ดูโหมดบันทึกเท่านั้น ควรฟังเสียงและตรวจความร้อนก่อนถ่ายยาว'),
 ('ภาพบุคคล',{'color':70,'dr':30},'ถ่ายย้อนแสงแล้วตรวจรายละเอียดผิวและส่วนสว่างในไฟล์ RAW ค่าความลึกสีบอกความสามารถของเซนเซอร์ ส่วนโทนผิวขึ้นกับแสงและการแต่งภาพด้วย'),
 ('ท่องเที่ยว',{'area':70,'movie':30},'เกณฑ์นี้เน้นบอดี้กะทัดรัดสำหรับคนที่ถ่ายคลิปด้วย ลองชั่งรวมเลนส์และแบตเตอรี่ก่อนจัดกระเป๋า เพราะพื้นที่กรอบด้านหน้าไม่ได้บอกความหนาหรือน้ำหนัก'),
 ('เลนส์มือหมุน',{'peaking':50,'evf':25,'ibis':25},'ตรวจเมาท์และอะแดปเตอร์ก่อนซื้อ ลองขยายภาพเพื่อเช็กจุดชัด หากใช้กันสั่นในบอดี้ ให้ตรวจว่ากรอกทางยาวโฟกัสของเลนส์ได้หรือไม่')]
FACTORS={'night':'Low-light ISO','burst':'ถ่ายต่อเนื่องสูงสุด','height':'ความสูงวิดีโอ','fps':'เฟรมเรตที่ความละเอียดนี้','color':'ความลึกสี','dr':'ช่วงรับแสง','area':'กรอบด้านหน้าขนาดเล็ก','movie':'โหมดวิดีโอ','peaking':'Focus Peaking','evf':'ช่องมองภาพ EVF','ibis':'กันสั่นในบอดี้'}
def factors(d,n):
    row=data_index(d,'camera')[n];lab=d['cameraLab']['records'].get(n,{})
    scores,burst,ref,_=assess(d,n);f=d['features']['records'].get(n,{})
    result={}
    def put(k,v,unit,score,url):
        if number(v) and v>0 and number(score) and https(url):
            result[k]=(min(100,max(0,score)),f'{v:g} {unit}',url)
    if same_sensor_method(lab,lab):
        for k,key,unit,lo,hi in [('night','iso','ISO',7,12),('color','color','bits',16,26),('dr','dr','EV',8,15)]:
            v=lab.get('lab',{}).get(key)
            if number(v) and v>0:put(k,v,unit,100*((math.log2(v) if k=='night' else v)-lo)/(hi-lo),lab['source'])
    put('burst',burst,'fps',scores['burst'],ref)
    video=f.get('video',{});mode=video.get('value') or {}
    if isinstance(mode,dict):
        for k,unit,top in [('height','px',2160),('fps','fps',60)]:
            v=mode.get(k)
            if number(v):put(k,v,unit,100*v/top,video.get('source'))
        if 'height' in result and 'fps' in result:
            result['movie']=(scores['movie'],f"{mode['height']:g}p · {mode['fps']:g} fps",video['source'])
    size=size_record(n,row)
    if size:
        w,h=size[0];area=w*h/100
        put('area',round(area,1),'ตร.ซม.',(180-area)*100/110,size[2])
    for k in ('peaking','evf','ibis'):
        obj=f.get(k,{});v=obj.get('value')
        if type(v) is bool and https(obj.get('source')):result[k]=(100*int(v),'มี' if v else 'ไม่มี',obj['source'])
    return result

def use_score(values,weights):
    if all(k in values for k in weights):
        return round(sum(values[k][0]*w for k,w in weights.items())/100,1)

def use_panel(d,a,b):
    names=(a,b);data=[factors(d,n) for n in names]
    parts=['<section class="use108"><h2>เลือกกล้องตามงานที่ถ่าย</h2><p>เลือกหัวข้อเพื่อดูเหตุผลและที่มาของคะแนนประเมินเต็ม 100</p>']
    for title,weights,tip in USES:
        points=[use_score(row,weights) for row in data]
        if None in points:label='ข้อมูลยังไม่ครบ'
        elif abs(points[0]-points[1])<3:label='คะแนนใกล้กัน'
        else:label=e(names[points.index(max(points))])+' นำ '+score_text(abs(points[0]-points[1]))+' คะแนน'
        parts.append(f'<details><summary>{title} <span>{label}</span></summary><div class="u108grid">')
        for n,v,total in zip(names,data,points):
            missing=[FACTORS[k] for k in weights if k not in v]
            parts.append('<div><strong>'+e(n)+'</strong><b>'+score_text(total)+'</b>')
            if missing:parts.append('<small>ขาด '+', '.join(missing)+'</small>')
            else:parts.append(f'<div class="u108track"><i style="width:{total}%"></i></div>')
            parts.append('</div>')
        parts.append('</div>')
        rows=[]
        for key,weight in weights.items():
            cells=[FACTORS[key]+f' · {weight}%']
            for row in data:
                if key not in row:cells.append('-');continue
                score,raw,url=row[key]
                cells.append(src(url,raw)+'<br><small>'+score_text(score*weight/100)+' / '+str(weight)+'</small>')
            rows.append(cells)
        parts.append(table(['เกณฑ์และน้ำหนัก',a,b],rows))
        if None not in points and points[0]!=points[1]:
            i=int(points[1]>points[0])
            best=max(weights,key=lambda k:(data[i][k][0]-data[1-i][k][0])*weights[k])
            parts.append('<p>ข้อได้เปรียบที่มีผลต่อคะแนนมากที่สุดของ '+e(names[i])+' คือ '+FACTORS[best]+'</p>')
        parts.append('<p>'+tip+'</p></details>')
    parts.append('<details><summary>วิธีอ่านคะแนนตามงาน</summary><p>เกณฑ์ทดลองของ Online2Easy ใช้สเปกและผลเซนเซอร์ที่มีลิงก์อ้างอิง กดค่าของกล้องเพื่อดูที่มา ตัวเลขใต้ค่าคือคะแนนหลังถ่วงน้ำหนัก ปัดเศษหลังรวม ต่างกันน้อยกว่า 3 คะแนนถือว่าใกล้กัน หากขาดข้อมูลจะแสดง - และงดจัดอันดับคู่นั้นในหัวข้อนี้</p><p>แปลงเป็น 0–100 ตามสัดส่วนและจำกัดที่ขอบช่วง ใช้ Low-light ISO 128–4096 ตามจำนวนสต็อป สี 16–26 bits ช่วงรับแสง 8–15 EV ถ่ายรัว 0–12 fps วิดีโอ 0–2160p และ 0–60 fps ในโหมดเดียวกัน น้ำหนัก 65/35 พื้นที่กว้าง × สูง 70 ตร.ซม. หรือน้อยกว่าได้เต็ม ตั้งแต่ 180 ตร.ซม. ได้ศูนย์ ฟีเจอร์ที่ยืนยันว่ามีได้เต็มส่วน หากยืนยันว่าไม่มีได้ศูนย์</p></details></section>')
    return ''.join(parts)
USECSS=""".use108{margin:22px 0;padding:clamp(12px,3vw,24px);border:1px solid #8886;border-radius:18px;overflow-wrap:anywhere}.use108 h2{margin-top:0}.use108 details{border-top:1px solid #8885;padding:0}.use108 summary{cursor:pointer;padding:14px 0;font-weight:bold}.use108 summary span{display:inline-block;font-size:.88em;padding:4px 10px;background:#8882;border-radius:12px;margin-left:5px}.use108 details[open] summary{border-bottom:3px solid #da7127}.u108grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:14px 0}.u108grid>div{min-width:0;background:#238ac515;border-radius:12px;padding:12px;--tone:#2986be}.u108grid>div+div{background:#ed82201a;--tone:#dc701c}.u108grid b{display:block;font-size:2rem}.u108track{height:9px;border-radius:9px;background:#8883}.u108track i{display:block;background:var(--tone);height:100%;border-radius:inherit}.use108 .scroll table{min-width:0;width:100%;table-layout:fixed}.use108 td,.use108 th{padding:8px 5px;white-space:normal;overflow-wrap:anywhere}@media(max-width:560px){.use108 summary span{display:block;margin:6px 0 0}.use108 table{font-size:14px}}"""

def compare(d,k,a,b):
    idx=data_index(d,k);x,y=idx[a],idx[b];p=pairpath(k,a,b);la=d[k+'Lab']['records'].get(a,{});lb=d[k+'Lab']['records'].get(b,{})
    va,vb=la.get('lab',{}),lb.get('lab',{})
    quality=eligible(d,k,a,b)[1]; comparable=same_sensor_method(la,lb)
    body='<div class="pair-hero">'
    for n,r in [(a,x),(b,y)]:
        sub=' · '.join(str(r.get(key) or '-') for key in (('type','sensor','mount') if k=='camera' else ('mount','focal','aperture')))
        body+='<section class="panel"><h2>'+e(n)+'</h2><p>'+e(sub)+'</p><p>'+link(p,modelpath(k,n),'รายละเอียดรุ่น')+'</p></section>'
    body+='</div><p class="evidence">'+e(quality)+'</p><h2>สเปกที่เปรียบเทียบได้</h2>'+table(['รายการ',a,b],[[e(lbl),value(x.get(key)),value(y.get(key))] for key,lbl in FIELDS[k]])+'<p>'+src(x.get('source'),a+' — สเปก')+' · '+src(y.get('source'),b+' — สเปก')+'</p>'
    if k=='camera':
        stats=body[body.index('<h2>สเปกที่เปรียบเทียบได้'):]
        body=graphics(d,a,b,la,lb,comparable) if va or vb else ''
        body+=use_panel(d,a,b)
        if x.get('profile107') or y.get('profile107'):body+=choices(d,[a,b])+profile_table(d,[a,b])
        body+=story(d,a,b,la,lb)
        body+='<p class="sources">รายละเอียดรุ่น &nbsp; '+link(p,modelpath(k,a),a)+' · '+link(p,modelpath(k,b),b)+'</p>'+stats
        body+='<details><summary>ดูตารางผลทดสอบและแหล่งอ้างอิง</summary>'
        body+='<h2>ผลทดสอบเซนเซอร์</h2><p>แสดงข้อมูลเดิม ผลต่างแสดงเฉพาะค่าที่อ้างอิง DXOMARK ทั้งสองรุ่น (รุ่นแรก − รุ่นที่สอง) ไม่ใช่คะแนนรวมกล้อง</p>'
        body+=table(['ตัวชี้วัด',a,b,'ผลต่าง'],[[e(lbl),value(va.get(key)),value(vb.get(key)),e(delta(va.get(key),vb.get(key),unit) if comparable else '—')] for key,lbl,unit in METRICS])
        body+='<p>'+src(la.get('source'),a+' — ผลทดสอบ')+' · '+src(lb.get('source'),b+' — ผลทดสอบ')+'</p>'
        body+='</details>'
        fa=d['features']['records'].get(a,{});fb=d['features']['records'].get(b,{})
        body+='<h2>ฟีเจอร์สำหรับใช้งานจริง</h2>'+table(['ฟีเจอร์',a,b],[[e(lbl),feature(fa.get(key,{})),feature(fb.get(key,{}))] for key,lbl in FEATURES])
        sa,sb=la.get('spec',{}),lb.get('spec',{})
        if not va and not vb:
            start=body.index('<details><summary>ดูตารางผลทดสอบและแหล่งอ้างอิง')
            body=body[:start]+body[body.index('</details>',start)+10:]
        if d['pairs'].get('showScores',True):body=score_panel(d,a,b)+weighted160(d,a,b)+body
        if sa or sb:body+='<h2>ข้อมูลสเปกเพิ่มเติม</h2>'+table(['ข้อมูล',a,b],[[e(lbl),value(sa.get(key)),value(sb.get(key))] for key,lbl in SPEC if key in sa or key in sb])+'<p>'+src(la.get('specSource'),a)+' · '+src(lb.get('specSource'),b)+'</p>'

    else:
        body+=prime160(x,y)+optics([a,b],[x,y])
        body+='<h2>ผลทดสอบเลนส์</h2><p>ข้อมูลผลทดสอบรายรุ่น ไม่สรุปว่าค่าต่างกันโดยไม่มีวิธีทดสอบที่เทียบกันได้</p><h3>'+e(a)+'</h3>'+lab_section(d,k,a)+'<h3>'+e(b)+'</h3>'+lab_section(d,k,b)
    body+=more160(k,[x,y])
    related=[(aa,bb) for aa,bb in d['pairs'].get(k+'Pairs',[]) if len({aa,bb}&{a,b})==1][:4]
    if related:body+='<h2>เปรียบเทียบกับรุ่นอื่น</h2><ul>'+''.join('<li>'+link(p,pairpath(k,aa,bb),aa+' vs '+bb)+'</li>' for aa,bb in related)+'</ul>'
    body+=reading([(a,x),(b,y)])
    body+='<h2>ข้อจำกัดของข้อมูล</h2><p>สเปกและผลทดสอบในฐานข้อมูลเดิมยังไม่ได้ตรวจสอบซ้ำทุกค่า ตัวเลขไม่ใช่ผลทดสอบของ Online2Easy เครื่องหมาย - หมายถึงยังไม่มีข้อมูลยืนยัน</p><p>'+link(p,'comparisons.html','เลือกคู่เปรียบเทียบอื่น')+' · <a href="'+BLOG+'#o2-catalog">เครื่องมือเปรียบเทียบบน Blogger</a></p>'
    url=d['pairs'].get('discussion',{}).get(p,'')
    action='<a href="'+e(url)+'#comments">อ่านและแสดงความคิดเห็นบน Blogger ↗</a>' if discussion_ok(url) else ''
    if action:body+='<section class="discussion"><h2>ความคิดเห็นจากผู้อ่าน</h2><p>คุณเคยใช้รุ่นไหนบ้าง? มาเล่าประสบการณ์การใช้งานกันครับ</p>'+action+'</section>'
    body=photos(k,p,[(a,x),(b,y)])+body
    return p,body.replace('<p>- · -</p>','').replace(' · -</p>','</p>').replace('<p>- · ','<p>')
CSS='''.pair-hero{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.pair-hero .panel{margin:0}.pair-hero h2{margin:0 0 8px}.evidence{padding:12px;border-left:4px solid #a34318;background:rgba(163,67,24,.07)}.scroll table{min-width:560px}th[scope=row]{background:transparent;font-weight:600}@media(max-width:600px){.pair-hero{grid-template-columns:1fr}.scroll table{min-width:500px}}'''
PICK='choose-camera.html'
PICK_STYLE="""#pick{border-top:4px solid #e47728;padding:18px;background:#80808010;border-radius:12px}#pick fieldset{margin:10px 0;border:0;padding:0}#pick label{margin:0}#pick .controls{display:grid;grid-template-columns:1fr 1fr;gap:14px}#pick select,#pick input[type=search]{display:block;width:100%;background:Canvas;color:CanvasText}#pick .options{display:flex;flex-wrap:wrap;gap:8px}#pick .options label,#pick button{background:#8881;color:inherit;padding:7px 12px;border:1px solid #8888;border-radius:22px;cursor:pointer}#pick .options label:has(:checked){background:#126090;color:white}#pick input{accent-color:#d56b22}#pick button{font-weight:700}#counts{font-weight:bold;margin:18px 0}#results{display:grid;gap:14px;grid-template-columns:repeat(2,minmax(0,1fr))}#results article{margin:0;overflow-wrap:anywhere;position:relative;padding:16px}#results h2{font-size:1.18rem;margin:0 0 4px}#results p{margin:6px 0}#results b{font-size:1.55rem}#results summary{cursor:pointer;font-weight:600}#results details{margin:9px 0}#results .track{background:#8883;height:7px;border-radius:8px;margin:4px 0 10px}#results i{display:block;background:#2082bb;height:100%;border-radius:8px}#results .rank{border-left:4px solid #ed852d;padding-left:8px}#results [hidden]{display:none!important}#results ul{margin:4px 0;padding-left:22px}@media(max-width:700px){#results,#pick .controls{grid-template-columns:1fr}}"""
PICK_JS=r"""
(()=>{
 const form=document.querySelector('#pick'), list=document.querySelector('#results'), rows=Array.from(list.children);
 const clean=s=>s.toLowerCase().replace(/[\s./_-]/g,'');
 function render(){
   const job=form.elements.job.value, terms=form.elements.query.value.trim().split(/\s+/).map(clean);
   const checks=Array.from(form.querySelectorAll('input:checked'),x=>x.value);
   let count=0,ranked=0,previous=null,place=0,unknown=0;
   document.querySelectorAll('.criterion').forEach(x=>x.hidden=x.dataset.job!==job);
   for(const row of rows){
     const block=row.querySelector('[data-job="'+job+'"]');
     row.points=block.dataset.score===''?null:Number(block.dataset.score);
     const tags=row.dataset.tags.split(' '),missing=row.dataset.missing.split(' ');
     const nameOkay=terms.every(t=>clean(row.dataset.search).includes(t));
     row.hidden=!nameOkay||!checks.every(k=>tags.includes(k));
     if(nameOkay && row.hidden && checks.every(k=>tags.includes(k)||missing.includes(k)))unknown++;
   }
   rows.sort((a,b)=>(b.points??-1)-(a.points??-1)||a.dataset.search.localeCompare(b.dataset.search));
   for(const row of rows){
     list.appendChild(row);if(row.hidden)continue;
     count++;
     if(row.points!==null){ ranked++; if(row.points!==previous)place=ranked;previous=row.points }
     row.querySelector('.rank').textContent=row.points===null?'ยังจัดอันดับไม่ได้':'อันดับ '+place+' ในผลค้นหา';
   }
   document.querySelector('#counts').textContent=(count?'พบ '+count+' รุ่น · มีคะแนน '+ranked+' รุ่น · ข้อมูลคะแนนยังไม่ครบ '+(count-ranked)+' รุ่น':'ไม่พบกล้องที่ตรงเงื่อนไข ลองลดตัวกรองหรือล้างคำค้น')+(unknown?' · อีก '+unknown+' รุ่นยังยืนยันฟีเจอร์ที่เลือกไม่ได้':'');
 }
 const key='o2.filters.110',boxes=[...form.querySelectorAll('input[type=checkbox]')];
 try{
   const saved=JSON.parse(sessionStorage.getItem(key));
   if(saved&&/^[0-4]$/.test(saved.job)&&Array.isArray(saved.tags)&&typeof saved.term==='string'){
    form.elements.job.value=saved.job;form.elements.query.value=saved.term;
    boxes.forEach(x=>x.checked=saved.tags.includes(x.value));
   }
 }catch{}
 function save(){
   try{sessionStorage.setItem(key,JSON.stringify({job:form.elements.job.value,term:form.elements.query.value,tags:boxes.filter(x=>x.checked).map(x=>x.value)}))}catch{}
 }
 form.addEventListener('input',save);form.addEventListener('change',save);
 form.addEventListener('reset',()=>{try{sessionStorage.removeItem(key)}catch{}});
 form.addEventListener('input',render);form.addEventListener('change',render);
 form.addEventListener('submit',e=>e.preventDefault());form.addEventListener('reset',()=>setTimeout(render,0));render();
})();
"""
def picker(d):
    filters={'ibis':'กันสั่นในบอดี้','peaking':'Focus Peaking','evf':'ช่องมองภาพ EVF','uhd':'วิดีโอ 4K ขึ้นไป','blog':'มีบทความในบล็อก','pair':'มีคู่เปรียบเทียบ'}
    options=''.join(f'<option value="{i}">{title}</option>' for i,(title,_,_) in enumerate(USES))
    chips=''.join(f'<label><input type="checkbox" value="{k}"> {v}</label>' for k,v in filters.items())
    out=['<style>'+PICK_STYLE+'</style><noscript>เปิด JavaScript เพื่อกรองและเรียงอันดับ ด้านล่างแสดงข้อมูลทุกรุ่น</noscript><form id="pick"><div class="controls"><label>งานที่ถ่าย<select name="job">'+options+'</select></label><label>ค้นหารุ่น ยี่ห้อ หรือเมาท์<input type="search" name="query" placeholder="เช่น M50 หรือ Sony"></label></div><fieldset><legend>ต้องการครบทุกข้อที่เลือก</legend><div class="options">'+chips+'</div></fieldset><button type="reset">ล้างตัวกรอง</button></form>']
    for i,(title,w,tip) in enumerate(USES):
        out.append(f'<p class="criterion" data-job="{i}"><strong>{title}</strong> · '+' + '.join(FACTORS[k]+' '+str(v)+'%' for k,v in w.items())+'<small>'+tip+'</small></p>')
    out.append('<small>คะแนนประเมินตามเกณฑ์ Online2Easy เต็ม 100 เท่ากันใช้อันดับร่วม ขาดข้อมูลจะแสดง - และแยกไว้ท้ายรายการ ตัวกรองเลือกเฉพาะฟีเจอร์ที่มีแหล่งอ้างอิง</small><p id="counts" role="status"></p><div id="results">')
    pairs={n:[] for n in data_index(d,'camera')}
    for a,b in d['pairs']['cameraPairs']:
        for n,other in ((a,b),(b,a)):pairs[n].append(link(PICK,pairpath('camera',a,b),'เทียบกับ '+other))
    for n,row in sorted(data_index(d,'camera').items()):
        values=factors(d,n);posts=articles(n,row)
        tests={k:values[k][0]>0 if k in values else None for k in ('ibis','peaking','evf')}
        video=d['features']['records'].get(n,{}).get('video',{}).get('value') or {}
        tests.update(uhd=video['height']>=2160 if 'height' in values else None,blog=bool(posts),pair=bool(pairs[n]))
        tags=' '.join(k for k,v in tests.items() if v);missing=' '.join(k for k,v in tests.items() if v is None)
        detail=' · '.join(e(row.get(k)) for k in ('type','sensor','mount'))
        search=e(n+' '+str(row.get('mount') or '')+' '+str(row.get('sensor') or ''))
        out.append(f'<article class="panel" data-tags="{tags}" data-missing="{missing}" data-search="{search}"><small class="rank"></small><h2>'+link(PICK,modelpath('camera',n),n)+'</h2><small>'+detail+'</small>')
        for i,(title,w,_) in enumerate(USES):
            total=use_score(values,w);score='' if total is None else str(total)
            out.append(f'<div class="criterion" data-job="{i}" data-score="{score}"><b>{score_text(total)}</b> / 100 · {title}')
            if score:out.append(f'<div class="track"><i style="width:{score}%"></i></div>')
            else:out.append('<small>ขาด '+', '.join(FACTORS[k] for k in w if k not in values)+'</small>')
            out.append('<details><summary>ดูคะแนนย่อยและที่มา</summary><ul>')
            for k,weight in w.items():
                val='-'
                if k in values:
                    s,raw,url=values[k];val=src(url,raw)+' · '+score_text(s*weight/100)+' / '+str(weight)
                out.append('<li>'+FACTORS[k]+' '+val+'</li>')
            out.append('</ul></details></div>')
        out.append('<small>'+' · '.join(filters[k] for k in ('ibis','peaking','evf','uhd') if tests[k])+'</small>')
        if pairs[n]:out.append('<details><summary>เปรียบเทียบ '+str(len(pairs[n]))+' คู่</summary><ul>'+''.join('<li>'+x+'</li>' for x in pairs[n])+'</ul></details>')
        for t,url in posts:out.append('<p>อ่านจากบล็อก · '+src(url,t)+'</p>')
        out.append('</article>')
    return ''.join(out)+'</div><script>'+PICK_JS+'</script>'

BLOG_MENU=[('','หน้าแรก'),('search?q=กล้อง','กล้อง'),('search?q=เลนส์','เลนส์'),('search?q=ซ่อม','ซ่อมบำรุง'),('search?q=แต่งภาพ','แต่งภาพ'),('search?q=Photowalk','Photowalk'),('search?q=AI','AI & Tech'),('#o2-video','Video Center'),('#o2-tools','เครื่องมือช่างภาพ'),('#o2-camera-db','ฐานข้อมูลกล้อง'),('#o2-catalog','เปรียบเทียบ / เลนส์')]
GEAR_MENU=[('index.html','GearLab'),('choose-camera.html','เลือกกล้องตามงาน'),('finder.html','Camera Finder'),('comparisons.html','เปรียบเทียบ'),('cameras.html','กล้องทุกรุ่น'),('lenses.html','เลนส์ทุกรุ่น'),('mounts.html','ตรวจสอบเมาท์')]
SOCIAL=[('https://facebook.com/online2easy','Facebook'),('https://www.flickr.com/photos/201231775@N03/','Flickr'),('https://www.youtube.com/@Online2easy','YouTube'),('https://github.com/pongallery','GitHub'),('https://itsamachom.github.io/EOS_ROM_MLV_Modify/','EOS ROM / MLV Modify')]
O2CSS="""
:root{--ob:#f5f5f2;--oc:#fff;--oi:#252729;--om:#62666b;--ol:#dedfdf;--oa:#a9431c;color-scheme:light;scroll-padding-top:88px}
html[data-night="1"]{--ob:#17191c;--oc:#23262a;--oi:#ededed;--om:#b6bbc2;--ol:#41454b;--oa:#ffad7c;color-scheme:dark}
body{margin:0;background:var(--ob);color:var(--oi);font:16px/1.75 'Noto Sans Thai',Tahoma,Arial,sans-serif}
main{max-width:1150px;min-height:48vh;overflow-wrap:anywhere;padding:12px 20px 22px}
main>p,.story p,.discussion p{font-family:'Noto Serif Thai',Tahoma,serif;line-height:1.9}
a{color:var(--oa)}small{color:var(--om)}.panel,th{background:var(--oc);border-color:var(--ol)}td,th{border-color:var(--ol)}
body input,body select,body textarea,body button{background:var(--oc);color:var(--oi);border-color:var(--ol)}
body .filters{top:88px}main:has(.library111)>h1{margin:24px 0 4px;letter-spacing:-.02em}main:has(.library111)>p{margin:6px 0 12px;color:var(--om)}html[data-night] body .cards a{border:1px solid var(--ol);background:var(--oc);font-weight:600;text-decoration:none}html[data-night] body .cards a:hover{border-color:var(--oa)}
.o2foot{max-width:1150px;text-align:center;padding:24px 16px;margin:24px auto}
.o2foot nav{padding:8px 0;justify-content:center}.o2foot nav a{color:var(--oi);padding:9px 16px}.o2foot h2{font-size:21px;margin:14px 0 4px}.o2foot p{color:var(--om);margin:4px 0 10px;font-size:14px}
.o2foot .return{display:flex;gap:16px;flex-wrap:wrap;justify-content:center;padding-bottom:15px;border-bottom:1px solid var(--ol);font-weight:bold}
a:focus-visible,button:focus-visible,summary:focus-visible{outline:3px solid var(--oa);outline-offset:3px}
"""
O2SCRIPT="""<script>(()=>{const root=document.documentElement;let dark=matchMedia('(prefers-color-scheme: dark)').matches;try{let v=localStorage.getItem('o2-gear-night');if(v!==null)dark=v==='1'}catch{}
function paint(){root.dataset.night=dark?'1':'0';document.querySelectorAll('.o2night').forEach(b=>{b.title=dark?'เปลี่ยนเป็นโหมดสว่าง':'เปลี่ยนเป็นโหมดมืด';b.setAttribute('aria-pressed',String(dark))})}
paint();document.addEventListener('DOMContentLoaded',()=>{paint();document.querySelectorAll('.o2night').forEach(b=>b.onclick=()=>{dark=!dark;paint();try{localStorage.setItem('o2-gear-night',root.dataset.night)}catch{}})})})();</script>"""
def article_index(d):
    result={}
    for kind in ('camera','lens'):
        by_url={}
        for n,row in data_index(d,kind).items():
            for title,url in articles(n,row):
                path=urlparse(url).path
                names=by_url.setdefault(path,set())
                if n in names:continue
                names.add(n)
                result.setdefault(path,[]).append([n,modelpath(kind,n)])
        for a,b in d['pairs'].get(kind+'Pairs',[]):
            for path,names in by_url.items():
                if a in names and b in names:result[path].insert(0,[a+' vs '+b,pairpath(kind,a,b)])
    return result

BRIDGE=r"""<script>
(()=>{
const store='o2.article.110',site='https://online2hobby.blogspot.com',incoming=new URLSearchParams(location.hash.slice(1));
const valid=p=>typeof p==='string'&&/^\/\d{4}\/\d{2}\/[\w%.-]+\.html$/.test(p);
let path=incoming.get('article'),night=incoming.get('o2night');
if(incoming.has('o2night')||incoming.has('article')){
 if(night==='0'||night==='1'){dark=night==='1';try{localStorage.setItem('o2-gear-night',night)}catch{}}
 try{if(valid(path))sessionStorage.setItem(store,path);else sessionStorage.removeItem(store)}catch{}
 try{history.replaceState(history.state,'',location.pathname+location.search)}catch{}
}else{
 try{
  let prev=document.referrer?new URL(document.referrer):null;
  if(prev&&prev.origin===site){
   path=prev.pathname;
   if(valid(path))sessionStorage.setItem(store,path);else sessionStorage.removeItem(store);
  }else if(!prev||prev.origin===location.origin)path=sessionStorage.getItem(store);
  else sessionStorage.removeItem(store);
 }catch{}
}
document.addEventListener('DOMContentLoaded',()=>{
 if(valid(path))document.querySelectorAll('[data-return-post]').forEach(a=>{a.href=site+path+'#o2-read-more';a.hidden=false});
});
})();
</script>"""
O2SCRIPT=O2SCRIPT.replace('paint();document.addEventListener',BRIDGE.split('<script>')[1].split('</script>')[0]+'paint();document.addEventListener')
def trail(p):
    parent='comparisons.html' if p.startswith('compare/') else 'cameras.html' if p.startswith('models/camera/') else 'lenses.html' if p.startswith('models/lens/') else None
    parts=['<a data-return-post hidden href="'+BLOG+'">← กลับบทความต้นทาง</a>']
    if parent:
        parts.append(link(p,parent,'← '+dict(GEAR_MENU)[parent]))
        if 'lens/' not in p:parts.append(link(p,PICK,'ผลค้นหากล้อง'))
    return '<div class="trail110">'+''.join(parts)+'</div>'

O2CSS+="""
.o2top{position:sticky;top:0;z-index:1000;background:#202426;color:#fafafa;border-bottom:1px solid #ffffff20}
.o2top>div{max-width:1150px;margin:auto;padding:0 20px;display:flex;align-items:center;gap:16px;height:70px}
.o2top a{text-decoration:none}.o2brand{color:#ff9869;font-size:22px;font-weight:700;letter-spacing:-.7px;white-space:nowrap}
.o2brand span{font-size:17px;color:#f0f2f2;font-weight:600;margin-left:10px;padding-left:10px;border-left:1px solid #ffffff40}
.o2top .main111{padding:0;margin:0;display:flex;gap:4px;font:600 15px/1.5 'Noto Sans Thai',Tahoma,sans-serif;align-items:center}
.main111 details{position:relative;padding:0;margin:0;border:0;background:none}
.main111 summary,.main111>a{list-style:none;cursor:pointer;display:flex;align-items:center;gap:9px;padding:10px;color:#edf0f3;border-radius:8px;white-space:nowrap}
.main111 summary::-webkit-details-marker{display:none}
.main111 summary:after{content:"";width:6px;height:6px;border-right:1.6px solid;border-bottom:1.6px solid;transform:rotate(45deg);margin-top:-4px}
.main111 details[open] summary:after{transform:rotate(225deg);margin-top:3px}
.main111 details[open] summary,.main111 summary:hover,.main111>a:hover,.main111 .here111{color:#ffb184;background:#ffffff0e}
.main111 section{position:absolute;left:0;top:calc(100% + 9px);width:258px;max-height:70vh;overflow:auto;border-radius:14px;border:1px solid var(--ol);background:var(--oc);box-shadow:0 12px 36px #0003;padding:9px}
.main111 section a{display:block;color:var(--oi);padding:10px 12px;border-radius:8px}
.main111 section a:hover,.main111 [aria-current]{color:var(--oa);background:var(--ob)}
.main111 section small{font-weight:400;margin-top:2px}
.tools111{margin-left:auto;display:flex;align-items:center;gap:12px;padding-left:16px;border-left:1px solid #ffffff30}
.o2top .o2night,.o2top .toggle111{display:grid;place-items:center;padding:0;width:40px;height:40px;border-radius:50%;color:#ffcb92;background:#ffffff0b;border:1px solid #ffffff33}
.o2top .toggle111{display:none;color:white;border-radius:10px}
.o2top button:hover{background:#ffffff22}.o2night svg,.toggle111 svg,.search111 svg{width:21px;height:21px;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;fill:none}
.o2night .sun111,[data-night="1"] .o2night .moon111{display:none}[data-night="1"] .o2night .sun111{display:block}
.o2top .o2home{background:#ffad82;color:#211f1e;border-radius:9px;font-size:14px;font-weight:700;padding:8px 14px;white-space:nowrap}.o2top .o2home:hover{background:#ffd3ba}
.trail110{max-width:1150px;margin:auto;font-size:14px}.trail110 a{display:inline-block;margin:14px 0 0 20px}
.trail110 [hidden],.o2foot [hidden],.library111 [hidden]{display:none!important}
.o2foot{background:var(--oc);border:1px solid var(--ol);border-radius:16px;width:calc(100% - 32px)}
.o2foot nav a{font-weight:600;font-size:14px;text-decoration:none;background:var(--ob);border-radius:9px}.o2foot nav a:hover{color:var(--oa)}
.o2foot details{margin:14px auto 0;max-width:460px;font-size:14px}.o2foot details a{display:inline-block;margin:6px 10px}.o2foot summary{cursor:pointer;color:var(--om)}
.o2top :focus-visible{outline:3px solid #ffad82;outline-offset:2px}
.library111{margin-top:24px}.search111{display:flex;align-items:center;gap:12px;background:var(--oc);border:1px solid var(--ol);border-radius:14px;padding:5px 18px;color:var(--oa);box-shadow:0 4px 18px #00000006}
.search111:focus-within{outline:2px solid var(--oa)}.search111 input{flex:1;min-width:0;border:none;color:var(--oi);background:transparent;outline:0;padding:10px 0;font-size:17px}
.tabs111{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:18px 0;border-bottom:1px solid var(--ol)}
.tabs111 button{background:none;padding:8px 12px;border:0;border-bottom:3px solid transparent;border-radius:0;color:var(--om);font-weight:600}
.tabs111 button[aria-pressed=true]{color:var(--oa);border-color:var(--oa)}
.tabs111 output{margin-left:auto;font-size:14px;color:var(--om)}
.list111{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.list111 a{display:grid;grid-template-columns:38px 1fr 18px;gap:15px;align-items:center;background:var(--oc);padding:18px;border:1px solid var(--ol);border-radius:14px;color:var(--oi);text-decoration:none;font-size:16px;font-weight:600;line-height:1.45}
.list111 a:hover{border-color:var(--oa);box-shadow:0 4px 14px #0001}.list111 i{display:grid;place-items:center;width:38px;height:38px;border-radius:12px;background:#ed7b231a;color:var(--oa)}
.list111 [data-kind=lens] i{color:#266b99;background:#268ab41a}[data-night="1"] [data-kind=lens] i{color:#8cd5ff}
.list111 svg{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:1.6;stroke-linejoin:round}.list111 em{display:block;font:700 11px/1.7 system-ui;letter-spacing:1.2px;color:var(--om)}.list111 b{color:var(--oa);font-size:20px}
@media(max-width:995px){
.o2top>div{height:62px;gap:10px;padding:0 12px}.o2top .toggle111{display:grid;order:-1}
.o2top .main111{display:none;position:absolute;inset:100% 0 auto;background:#202426;max-height:calc(100dvh - 62px);overflow:auto;padding:10px 14px 20px;box-shadow:0 18px 22px #0003}
.o2top .main111.expanded{display:block}.main111 section{position:static;width:100%;box-shadow:none;max-height:none}.main111 summary{justify-content:space-between}
.tools111{border:none;padding:0;gap:8px}.o2brand{font-size:19px}.o2brand span{font-size:14px}
}
@media(max-width:700px){.list111{grid-template-columns:1fr}.list111 a{padding:14px}.tabs111 button{padding:8px 6px;font-size:14px}.tabs111 output{font-size:13px}.o2top .o2home{padding:8px;font-size:13px}.search111 input{font-size:16px}.o2foot nav{gap:8px}}
@media(max-width:465px){.o2brand span{display:block;border:0;padding:0;margin:0;font-size:12px;letter-spacing:1px}.o2brand{line-height:1.25;font-size:17px}.o2top>div{gap:6px;padding:0 8px}.tools111{gap:5px}}
"""
O2CSS+="""
.brands112{display:flex;align-items:center;gap:12px;white-space:nowrap}
.o2top .gearlab112{font-size:17px;font-weight:700;color:#fff;border-left:1px solid #ffffff50;padding-left:12px;line-height:1.4}
.o2top .brands112 a:hover{text-decoration:underline;text-underline-offset:5px}
.o2top .main111 details section{overflow-y:auto;overscroll-behavior:contain}
@media(max-width:465px){.brands112{flex-direction:column;align-items:flex-start;gap:1px}.o2top .gearlab112{font-size:14px;padding:0;border:none}.brands112 a{display:flex;min-height:24px;align-items:center}}
"""
MENU111="""<script>(()=>{const topbar=document.querySelector('.o2top'),nav=topbar.querySelector('nav'),toggle=topbar.querySelector('.toggle111'),groups=[...nav.querySelectorAll('details')];
function close(except){groups.forEach(g=>{if(g!==except)g.open=false})}
function mobile(open){toggle.setAttribute('aria-expanded',String(open));nav.classList.toggle('expanded',open);if(!open)close()}
toggle.onclick=()=>mobile(!nav.classList.contains('expanded'));
groups.forEach(g=>g.addEventListener('toggle',()=>{if(g.open)close(g)}));
document.addEventListener('click',e=>{if(!nav.contains(e.target)&&!toggle.contains(e.target)||e.target.closest('a'))mobile(false)});
document.addEventListener('keydown',e=>{if(e.key!=='Escape')return;const g=groups.find(x=>x.open);if(g){close();g.querySelector('summary').focus()}else if(nav.classList.contains('expanded')){mobile(false);toggle.focus()}});
document.addEventListener('focusin',e=>{if(!nav.contains(e.target)&&!toggle.contains(e.target))mobile(false)});
window.addEventListener('pageshow',()=>mobile(false))
})();</script>"""
def header109(p):
    current='comparisons.html' if p.startswith('compare/') else 'cameras.html' if 'models/camera/' in p else 'lenses.html' if 'models/lens/' in p else p
    def group(label,items):
        active=any(u==current for u,t,hint in items)
        inner=''
        for u,t,hint in items:
            href=u if https(u) else rel(p,u)
            attr=' aria-current="page"' if current==u else ''
            inner+=f'<a href="{e(href)}"{attr}>{e(t)}'+('<small>'+e(hint)+'</small>' if hint else '')+'</a>'
        return '<details><summary class="'+('here111' if active else '')+'">'+label+'</summary><section>'+inner+'</section></details>'
    choose=group('เลือกกล้อง',[(PICK,'เลือกตามงานที่ถ่าย','จัดอันดับตามงานและฟีเจอร์'),('finder.html','Camera Finder','กรองตามงบประมาณและเมาท์')])
    gear=group('ฐานข้อมูล',[('kit.html','จับคู่กล้องกับเลนส์','มุมรับภาพ น้ำหนัก และเมาท์'),('cameras.html','กล้องทุกรุ่น',''),('lenses.html','เลนส์ทุกรุ่น',''),('mounts.html','ตรวจสอบเมาท์',''),(BLOG+'#o2-tools','เครื่องมือช่างภาพ',''),(BLOG+'#o2-camera-db','ฐานข้อมูลกล้องบนบล็อก',''),(BLOG+'#o2-catalog','เปรียบเทียบแบบโต้ตอบ','')])
    blog=group('บทความ',[(BLOG+u,t,'') for u,t in BLOG_MENU[1:8]]+[(BLOG+'p/blog-page.html','เกี่ยวกับเรา',''),(BLOG+'p/online2easy.html','ถ่ายภาพกับการเยียวยาจิตใจ','')])
    compare=link(p,'comparisons.html','เปรียบเทียบ')
    if current=='comparisons.html':compare=compare.replace('<a ','<a class="here111" aria-current="page" ')
    return f'''<header class="o2top" id="o2top"><div><div class="brands112"><a class="o2brand" aria-label="หน้าแรกบล็อก Online2Easy" href="{BLOG}">Online2Easy</a><a class="gearlab112" aria-label="หน้าแรก GearLab" href="{rel(p,'index.html')}">GearLab</a></div>
<button type="button" class="toggle111" aria-label="เมนูหลัก" aria-expanded="false" aria-controls="pages111"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg></button>
<nav id="pages111" class="main111" aria-label="เมนูหลัก">{choose}{compare}{gear}{blog}</nav>
<div class="tools111"><button type="button" class="o2night" aria-label="โหมดมืด" title="สลับโหมดสี"><svg class="moon111" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 14a9 9 0 0 1-11-11A9.2 9.2 0 1 0 21 14Z"/></svg><svg class="sun111" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/></svg></button><a class="o2home" href="{BLOG}">← กลับบล็อก</a></div></div></header>'''+MENU111+trail(p)

PAIRJS=r"""<script>(()=>{const container=document.querySelector('.library111'),input=container.querySelector('input'),buttons=[...container.querySelectorAll('button')],rows=[...container.querySelectorAll('[data-kind]')];let type='all';
function norm(s){return s.toLowerCase().replace(/[\s._/-]+/g,'')}
function render(){
 const tokens=input.value.trim().toLowerCase().split(/\s+|เทียบกับ|กับ/).filter(t=>!['vs','vs.','v'].includes(t)).map(norm);
 let found=0;
 rows.forEach(row=>{row.hidden=(type!=='all'&&type!==row.dataset.kind)||!tokens.every(t=>row.dataset.names.split('|').some(name=>name.trim().split(/\s+/).some(part=>norm(part).includes(t))||norm(name).startsWith(t)||norm(name.replace(/^\S+\s+/, '')).startsWith(t)));if(!row.hidden)found++});
 buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.value===type)));
 container.querySelector('output').textContent=found+' จาก '+rows.length+' คู่';
 container.querySelector('p').hidden=found>0;
}
input.addEventListener('input',render);buttons.forEach(b=>b.onclick=()=>{type=b.value;render()});render()
})();</script>"""
def pair_shelf(d,p):
    blocks=[]
    for k,icon in [('camera','<path d="M2 7h5l2-3h6l2 3h5v13H2Z"/><circle cx="12" cy="13" r="4"/>'),('lens','<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12a7 3 0 0 0 14 0V6M5 12a7 3 0 0 0 14 0"/>')]:
        for a,b in d['pairs'].get(k+'Pairs',[]):
            blocks.append(f'<a data-kind="{k}" data-names="{e(a)} | {e(b)}" href="{rel(p,pairpath(k,a,b))}"><i><svg viewBox="0 0 24 24" aria-hidden="true">{icon}</svg></i><span>{e(a)}<em>VS</em>{e(b)}</span><b aria-hidden="true">→</b></a>')
    return '''<section class="library111"><label class="search111"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg><input id="search-pairs" aria-label="ค้นหาคู่เปรียบเทียบ" type="search" placeholder="ค้นหารุ่น เช่น 550D หรือ 550D vs 600D"></label>
<div class="tabs111" role="group" aria-label="กรองประเภท"><button value="all" aria-pressed="true">ทั้งหมด</button><button value="camera">กล้อง</button><button value="lens">เลนส์</button><output aria-live="polite"></output></div><div class="list111">'''+''.join(blocks)+'</div><p hidden>ไม่พบคู่ที่ตรงกัน ลองเปลี่ยนชื่อรุ่นหรือเลือก “ทั้งหมด”</p></section>'+PAIRJS
def footer109(p):
    icons=''.join('<a href="'+u+'" target="_blank" rel="noopener noreferrer">'+e(t)+'</a>' for u,t in SOCIAL)
    return '<footer class="o2foot"><div class="return"><a data-return-post hidden href="https://online2hobby.blogspot.com/">← กลับบทความต้นทาง</a>'+src(BLOG,'← กลับหน้าแรก Online2Easy')+link(p,'index.html','หน้าแรก GearLab')+src(BLOG+'#o2-catalog','เปรียบเทียบแบบโต้ตอบ')+'<a href="#o2top">↑ กลับด้านบน</a></div><h2>ติดตาม Online2Easy</h2><p>เรื่องราวการถ่ายภาพ กล้อง เลนส์ และเทคโนโลยี</p><nav aria-label="ช่องทางติดตาม">'+icons+link(p,'comparisons.html','คลังคู่เปรียบเทียบ')+'</nav><small>GearLab เป็นส่วนหนึ่งของบล็อก Online2Easy · Photo Hobby</small><details><summary>จัดการเว็บไซต์</summary>'+link(p,'manager.html','จัดการฐานข้อมูล')+src(BLOG+'#o2-system','ตรวจสอบสถานะระบบ')+'</details></footer>'
def theme109(g,urls):
    css=O2CSS+CSS160
    # Scope the chart overrides without changing the legacy Finder stylesheet.
    def palette(m):
        return ''.join('html[data-night="1"] '+part.strip()+'{'+props+'}' for sel,props in re.findall(r'([^{}]+)\{([^{}]*)\}',m[1]) for part in sel.split(','))
    chart=g/'studio-comparison.css'
    chart.write_text(re.sub(r'@media\(prefers-color-scheme:dark\)\{((?:[^{}]|\{[^{}]*\})*)\}',palette,chart.read_text(encoding='utf-8')),encoding='utf-8')
    css+='html[data-night="1"] .yes{color:#7ce2a9}html[data-night="1"] .no{color:#ffa59b}html[data-night="0"] .yes{color:#176339}html[data-night="0"] .no{color:#97372c}'
    css+='html[data-night]{--accent:var(--oa);--muted:var(--om);--border:var(--ol);--surface:var(--oc)}'
    (g/'online2easy.css').write_text(css,encoding='utf-8')
    for p in set(urls)|{'manager.html'}:
        f=g/p
        if not f.is_file():continue
        s=f.read_text(encoding='utf-8')
        head='<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+Thai:wght@400;600;700&amp;family=Noto+Serif+Thai:wght@400;700&amp;display=swap" media="print" onload="this.media=\'all\'"><link rel="stylesheet" href="'+rel(p,'online2easy.css')+'">'+O2SCRIPT
        s=re.sub(r'<!--o2head-->.*?<!--/o2head-->','',s,flags=re.S)
        s=s.replace('</head>','<!--o2head-->'+head+'<!--/o2head--></head>')
        s=re.sub(r'(<body[^>]*>)\s*(?:<nav>.*?</nav>|<!--o2nav-->.*?<!--/o2nav-->)',lambda m:m[1]+'<!--o2nav-->'+header109(p)+'<!--/o2nav-->',s,count=1,flags=re.S)
        s=re.sub(r'<footer[^>]*>.*?</footer>',lambda m:footer109(p),s,count=1,flags=re.S)
        if s.count('<!--o2nav-->')!=1 or 'class="o2foot"' not in s:raise ValueError('ตรวจโครงสร้างเมนู '+p)
        f.write_text(s,encoding='utf-8')

DETAIL160={
 'camera':[('grams','น้ำหนักพร้อมแบตเตอรี่ (กรัม)'),('shots','ภาพต่อการชาร์จ (CIPA)'),('codec','Codec และโหมด'),('rolling','Rolling shutter (ms)'),('noise','ISO สูง • รายละเอียดและนอยส์'),('tracking','AF ติดตาม'),('batteryMode','เงื่อนไขทดสอบแบตเตอรี่')],
 'lens':[('grams','น้ำหนัก (กรัม)'),('minfocus','ระยะใกล้สุด (เมตร)'),('macro','กำลังขยายสูงสุด (เท่า)'),('ca','ความคลาดสี'),('distort','ความบิดเบี้ยว'),('manual','การโฟกัสมือหมุน'),('short','ทางยาวโฟกัสเริ่มต้น (มม.)'),('long','ทางยาวโฟกัสปลาย (มม.)')]}
def validate160(r,k):
    t=r.get('extra160',{})
    if not isinstance(t,dict):raise ValueError('ข้อมูลเพิ่มเติมผิดรูปแบบ')
    if not t:return
    if not set(t).issubset({x for x,_ in DETAIL160[k]}|{'labURL','specURL','method'}):raise ValueError('ตรวจฟิลด์เพิ่มเติม '+name(r))
    for fields in (('rolling','noise','tracking','ca','distort'),('grams','shots','codec','minfocus','macro','manual','short','long','batteryMode')):
        if not any(known(t.get(x)) for x in fields):continue
        test='rolling' in fields
        if not https(t.get('labURL' if test else 'specURL')):raise ValueError('ระบุแหล่งข้อมูล HTTPS สำหรับ '+name(r))
        if test and not str(t.get('method') or '').strip():raise ValueError('ระบุวิธีทดสอบ '+name(r))
    for x in ('grams','shots','rolling','minfocus','macro','short','long'):
        if x in t and not (number(t[x]) and 0<t[x]<=1000000):raise ValueError(name(r)+' ตรวจ '+x)
    for key in ('method','noise','ca','codec','distort','tracking','batteryMode','manual'):
        if key in t and (not isinstance(t[key],str) or not t[key].strip()):raise ValueError('ตรวจข้อความ '+key)
    if 'long' in t and ('short' not in t or t['long']<t['short']):raise ValueError(name(r)+' ตรวจช่วงโฟกัส')
def prime160(x,y):
    import re
    mm=[re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)\s*mm',str(r.get('focal','')),re.I) for r in (x,y)]
    ap=[re.fullmatch(r'f/?([0-9]+(?:\.[0-9]+)?)',str(r.get('aperture','')),re.I) for r in (x,y)]
    body='<section class="panel"><h2>ภาพที่ได้ต่างกันอย่างไร</h2>'
    if all(mm):
        a,b=[float(m[1]) for m in mm if m]
        if a>0 and b>0:
            body+='<p>'+('ทางยาวโฟกัสเท่ากัน มุมรับภาพจึงใกล้เคียงกันเมื่อใช้เซนเซอร์ขนาดเดียวกัน' if a==b else f'ที่ตำแหน่งถ่ายเดียวกันบนเซนเซอร์ขนาดเท่ากัน เลนส์ {max(a,b):g} มม. ให้ภาพวัตถุไกลใหญ่กว่าระยะ {min(a,b):g} มม. ประมาณ {max(a,b)/min(a,b):.2f} เท่า ระยะที่สั้นกว่าเก็บฉากรอบตัวแบบได้มากกว่า')+'</p>'
            body+=table(['ตัวคูณสมมติ',name(x),name(y)],[[str(c)+'×',f'{a*c:g} มม.',f'{b*c:g} มม.'] for c in (1,1.5,1.6,2)])+'<small>มุมรับภาพเทียบฟูลเฟรมโดยสมมติว่าเลนส์ครอบคลุมเซนเซอร์และไม่มีชิ้นเลนส์แปลงระยะ ตรวจเมาท์และวงภาพจริงก่อนใช้</small>'
    if all(ap):
        a,b=[float(m[1]) for m in ap if m]
        if a>0 and b>0:body+='<p>'+('รูรับแสงกว้างสุดเท่ากัน แต่การส่งผ่านแสงและความคมอาจต่างกัน' if a==b else f'เมื่อเปิดกว้างสุด f/{min(a,b):g} รับแสงตามทฤษฎีมากกว่า f/{max(a,b):g} ประมาณ {2*math.log2(max(a,b)/min(a,b)):.2f} สต็อป โดยยังไม่คิดการสูญเสียแสงในเลนส์')+'</p>'
    return body+'<p>'+('เมาท์ต่างกัน ตรวจรุ่นอะแดปเตอร์และระบบโฟกัส' if x.get('mount')!=y.get('mount') else 'ตรวจการรองรับบอดี้และโหมดโฟกัสตามรุ่น')+'</p></section>'

def more160(k,rs):
    data=[r.get('extra160',{}) for r in rs];parts=[]
    for test in (False,True):
        fields=[(x,l) for x,l in DETAIL160[k] if (x in ('rolling','noise','tracking','ca','distort'))==test]
        rows=[[l]+[value(t.get(x)) for t in data] for x,l in fields if any(known(t.get(x)) for t in data)]
        if not rows:continue
        if test:rows.append(['วิธีทดสอบ']+[e(t.get('method')) for t in data])
        rows.append(['หลักฐาน']+[src(t.get('labURL' if test else 'specURL')) for t in data])
        parts.append('<section class="panel"><h2>'+('ผลทดสอบเพิ่มเติม' if test else 'สเปกเพิ่มเติม')+'</h2>'+table(['รายการ']+[name(r) for r in rs],rows)+('<small>อ่านร่วมกับโหมดและวิธีวัดของแต่ละรุ่น ไม่จัดอันดับข้ามวิธีทดสอบ</small>' if test else '')+'</section>')
    return ''.join(parts)
def weighted160(d,a,b):
    if not d['pairs'].get('showScores',True):return ''
    vals=[assess(d,n)[0] for n in (a,b)]
    lines=[]
    for key,title,w in [('still','ภาพนิ่ง',50),('movie','โหมดวิดีโอ',25),('burst','ถ่ายต่อเนื่อง',25)]:
        x,y=[r[key] for r in vals]
        lines.append(f'<label>{title} <output>{w}</output><input style="width:100%" type="range" min="0" max="100" value="{w}" data-x="{score_text(x)}" data-y="{score_text(y)}"></label>')
    return '<details class="panel"><summary>ลองปรับน้ำหนักคะแนนตามงานของคุณ</summary><p>'+e(a)+' / '+e(b)+'</p>'+''.join(lines)+"""<strong role="status"></strong><small>เทียบเฉพาะหมวดที่เลือก ต้องมีข้อมูลครบทั้งคู่ คำนวณจากคะแนนย่อยที่แสดงและหารด้วยผลรวมน้ำหนัก</small><button type="button">คืนค่าเริ่มต้น</button>
<script>(()=>{const box=document.currentScript.parentElement,rs=[...box.querySelectorAll('input')];function calc(){
 let w=0,a=0,b=0,missing=false;
 for(const r of rs){const t=+r.value;r.previousElementSibling.textContent=t;if(!t)continue;
 if(r.dataset.x==='-'||r.dataset.y==='-')missing=true;
 w+=t;a+=t*r.dataset.x;b+=t*r.dataset.y}
 box.querySelector('strong').textContent=!w?'เลือกอย่างน้อยหนึ่งหมวด':missing?'ข้อมูลยังไม่ครบ ลองตั้งหมวดที่ขาดเป็น 0':(a/w).toFixed(1)+' / '+(b/w).toFixed(1)+' คะแนน'}
 box.oninput=calc;box.querySelector('button').onclick=()=>{rs.forEach(r=>r.value=r.defaultValue);calc()};calc()})();</script></details>"""
def home160(d):
    counts=[(len(data_index(d,'camera')),'กล้อง','cameras.html'),(len(data_index(d,'lens')),'เลนส์','lenses.html'),(sum(len(d['pairs'].get(k+'Pairs',[])) for k in ('camera','lens')),'คู่เปรียบเทียบ','comparisons.html')]
    return '''<section class="welcome160"><small>ONLINE2EASY &nbsp; / &nbsp; GEARLAB</small><h2>วันนี้อยากเลือกกล้องแบบไหน?</h2><p>เริ่มจากงานที่ถ่าย หรือเลือกเลนส์ที่มีอยู่เพื่อดูว่าต้องใช้เมาท์แบบไหน</p><div><a href="choose-camera.html">เลือกกล้องตามงาน →</a> <a href="comparisons.html">ค้นหาคู่เปรียบเทียบ</a> <a href="kit.html">ลองจับคู่กล้องกับเลนส์</a></div></section><div class="stats160">'''+''.join(f'<a href="{u}"><b>{n}</b> {t}</a>' for n,t,u in counts)+'</div><h2>บทความจาก Online2Easy</h2>'+''.join('<p>'+src(BLOG+path.lstrip('/'),t)+'</p>' for path,t in list({urlparse(url).path:title for kind in ('camera','lens') for n,r in data_index(d,kind).items() for title,url in articles(n,r)}.items())[:5])+'<p>'+src(BLOG,'อ่านบทความทั้งหมด →')+'</p>'
def kit160(d,g):
    mounts=read(g/'mounts.json');codes={m['name']:m['id'] for m in mounts['mounts']}
    codes.update({'Canon EF / EF-S':'efs','Nikon F (DX)':'f','Sony E':'e','Pentax K':'k'})
    def opts(k):
        arr=[]
        for n,r in sorted(data_index(d,k).items()):
            t=r.get('extra160',{});size=size_record(n,r) if k=='camera' else None
            crop=math.hypot(36,24)/math.hypot(*size[1]) if size else ''
            f=t.get('short','');z=t.get('long',f)
            match=re.fullmatch(r'([0-9.]+)(?:[-–]([0-9.]+))?\s*mm',str(r.get('focal','')),re.I)
            if match and not f:f=match[1];z=match[2] or f
            arr.append(f'<option value="{e(codes.get(r.get("mount"),"unknown"))}" data-id="{slug(n)}" data-m="{e(r.get("mount"))}" data-g="{t.get("grams","")}" data-c="{crop}" data-f="{e(f)}" data-z="{e(z)}" data-link="{modelpath(k,n)}">{e(n)}</option>')
        return ''.join(arr)
    return '<section class="panel" id="kit160"><label>กล้อง <select>'+opts('camera')+'</select></label><label>เลนส์ <select>'+opts('lens')+'''</select></label><label>กรณีทดลองระยะอื่น ใส่ทางยาวโฟกัสจริง (มม.) <input type="number" min="0.1" step="any" placeholder="ตามเลนส์"></label><div role="status"></div><a href="mounts.html">ตรวจเมาท์และตัวอย่างอะแดปเตอร์</a><p><small>คำนวณมุมรับภาพด้วยเส้นทแยงมุมเซนเซอร์เทียบ 36 × 24 มม. ไม่รวมตัวคูณจากออปติก น้ำหนักไม่รวมอะแดปเตอร์ ตรวจวงภาพ ระยะชนกระจก ระบบไฟฟ้าและ AF ก่อนใช้งานเสมอ</small></p></section>
<script>(()=>{const data='''+json.dumps(mounts,ensure_ascii=False).replace('<','\\u003c')+''';
const el=document.querySelector('#kit160'),[a,b]=el.querySelectorAll('select'),f=el.querySelector('input'),out=el.querySelector('[role=status]');
const args=new URLSearchParams(location.hash.slice(1));
for(const [select,key] of [[a,'camera'],[b,'lens']]){const index=Array.from(select.options).findIndex(o=>o.dataset.id===args.get(key));if(index>=0)select.selectedIndex=index}
function show(){const x=a.selectedOptions[0],y=b.selectedOptions[0],c=x.dataset,l=y.dataset;
const src=data.mounts.find(m=>m.id===y.value),dst=data.mounts.find(m=>m.id===x.value);
out.replaceChildren();
function line(s){const p=document.createElement('p');p.textContent=s;out.append(p)}
line(l.m+' → '+c.m);
if(!src||!dst)line('ตรวจรุ่นเมาท์จริงก่อน ยังสรุปไม่ได้');
else if(src.id==='efs'&&dst.id==='ef')line('ไม่ควรติด EF-S กับบอดี้ EF โดยตรง');
else if(src.id===dst.id||src.id==='ef'&&dst.id==='efs')line('อยู่ในกลุ่มเมาท์เดียวกัน ตรวจรุ่นย่อยและวงภาพก่อนติดตั้ง');
else{const gap=src.ffd-dst.ffd;line(gap>0?'ส่วนต่างระยะหน้าแปลน '+gap.toFixed(2)+' มม. อาจใช้อะแดปเตอร์ได้ ต้องตรวจรุ่นจริง':'ระยะหน้าแปลนไม่พอสำหรับอะแดปเตอร์ธรรมดาที่โฟกัสถึงอินฟินิตี้');
for(const ex of data.examples.filter(t=>t.lens===src.id&&t.body===dst.id&&/^https:\\/\\//.test(t.source))){const link=document.createElement('a');link.href=ex.source;link.textContent=ex.name;out.append(link)}}
const v=f.value?+f.value:+l.f,z=f.value?v:+l.z;
line('มุมรับภาพเทียบฟูลเฟรม · '+(v>0&&z>=v&&+c.c>0?(v*c.c).toFixed(1)+(z>v?'–'+(z*c.c).toFixed(1):'')+' มม.':'-'));
line('น้ำหนักรวม · '+(+c.g>0&&+l.g>0?(+c.g + +l.g).toFixed(0)+' กรัม':'-'));
for(const r of [x,y]){const a=document.createElement('a');a.href=r.dataset.link;a.textContent=r.textContent;out.append(a,document.createTextNode(' · '))}}
el.oninput=show;el.onchange=show;show()})();</script>'''
CSS160=""".welcome160{padding:clamp(18px,4vw,44px);background:linear-gradient(120deg,#18232b,#203947);border-radius:20px;color:#fff}.welcome160 small{color:#ffad82;letter-spacing:2px}.welcome160 h2{font-size:clamp(23px,4vw,36px);margin:15px 0}.welcome160 a{display:inline-block;margin:6px 8px 6px 0;padding:10px 16px;border-radius:10px;border:1px solid #ffffff55;color:white;text-decoration:none}.welcome160 a:first-child{background:#ffad82;color:#202426;font-weight:bold}.stats160{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:18px 0}.stats160 a{background:var(--oc);color:var(--oi);padding:14px;border:1px solid var(--ol);border-radius:12px;text-align:center;text-decoration:none}.stats160 b{display:block;color:var(--oa);font-size:26px}#kit160 select{width:100%}#kit160 [role=status]{padding:12px 18px;background:var(--ob);border-left:3px solid var(--oa);margin:12px 0}.info160{padding:14px 18px;border-left:4px solid var(--oa);background:var(--oc);border-radius:8px}"""
def collections160(g,d,k,idx,idxname,urls,generated):
    directory=''
    for key,caption in [('brand','ยี่ห้อ')]+([('type','ประเภท')] if k=='camera' else []):
        groups={}
        for n,r in idx.items():
            if r.get(key):groups.setdefault(r[key],[]).append(n)
        used=set()
        for tag,models in sorted(groups.items()):
            if len(models)<2 or not slug(tag):continue
            p='collections/'+k+'-'+key+'-'+slug(tag)+'.html'
            if p in used:raise ValueError('ชื่อกลุ่มซ้ำ '+tag)
            used.add(p);title=('กล้อง' if k=='camera' else 'เลนส์')+' '+tag
            spec=FIELDS[k]
            chart=table(['รุ่น']+[t for _,t in spec],[[n]+[value(idx[n].get(field)) for field,_ in spec] for n in sorted(models)])
            entries=''.join('<li>'+link(p,modelpath(k,n),n)+'</li>' for n in sorted(models))
            related=[(a,b) for a,b in d['pairs'].get(k+'Pairs',[]) if a in models and b in models]
            content='<h2>สเปกสำคัญ</h2>'+chart+'<h2>ข้อมูลรายรุ่น</h2><ul>'+entries+'</ul>'
            if related:content+='<h2>เปรียบเทียบภายในกลุ่ม</h2><ul>'+''.join('<li>'+link(p,pairpath(k,a,b),a+' vs '+b)+'</li>' for a,b in related)+'</ul>'
            page(g,p,title+' · ข้อมูลและสเปก',f'เลือกดู {title} ทั้ง {len(models)} รุ่น เรียกดูสเปกและคู่เปรียบเทียบในกลุ่มเดียวกัน',content)
            directory+=link(idxname,p,title+' ('+str(len(models))+')');urls.append(p);generated.append(p)
    return '<div class="cards">'+directory+'</div>' if directory else ''

def index160(k,idx,p):
    parts=[]
    for field,label in [('brand','ยี่ห้อ'),('type','ประเภท') if k=='camera' else ('mount','เมาท์')]:
        groups={}
        for n,r in sorted(idx.items()):groups.setdefault(str(r.get(field) or 'อื่น ๆ'),[]).append(n)
        parts.append('<h2>'+label+'</h2>')
        for title,names in sorted(groups.items()):
            parts.append('<details class="panel"><summary>'+e(title)+' · '+str(len(names))+' รุ่น</summary><ul>'+''.join('<li>'+link(p,modelpath(k,n),n)+'</li>' for n in names)+'</ul></details>')
    return ''.join(parts)
def seo160(g,pages):
    for p in pages:
        f=g/p;s=f.read_text(encoding='utf8')
        label=html.unescape(re.search('<h1[^>]*>(.*?)</h1>',s,re.S)[1])
        parent='comparisons.html' if p.startswith('compare/') else 'cameras.html' if p.startswith('models/camera/') else 'lenses.html' if p.startswith('models/lens/') else None
        crumbs=[('GearLab','index.html')] if p!='index.html' else []
        if parent:crumbs.append((dict(GEAR_MENU)[parent],parent))
        crumbs.append((label,p))
        meta={'@context':'https://schema.org','@type':'CollectionPage' if p.startswith('collections/') or p in ('cameras.html','lenses.html','index.html','comparisons.html') else 'WebPage','url':BASE+p,'name':label,'inLanguage':'th','isPartOf':{'@type':'WebSite','name':'Online2Easy','url':BLOG}}
        if len(crumbs)>1:meta['breadcrumb']={'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i,'name':n,'item':BASE+u} for i,(n,u) in enumerate(crumbs,1)]}
        s=re.sub(r'<script id="seo160".*?</script>','',s,flags=re.S)
        s=s.replace('</head>','<script id="seo160" type="application/ld+json">'+json.dumps(meta,ensure_ascii=False).replace('<','\\u003c')+'</script></head>')
        f.write_text(s,encoding='utf8',newline='\n')

def build(root,write_script=True,temporary_copy=False,cache=None):
    root=Path(root);g=root/'gearlab';d=load(root);errors,warnings=validation(d)
    if errors:raise ValueError('\n'.join(errors))
    urls=[];pairlinks=[];generated=[];reused=set()
    if cache:
        cache=Path(cache);cache.mkdir(parents=True,exist_ok=True)
        common=sha(__file__ if isinstance(__file__,Path) else Path(__file__))+json.dumps(d['pairs'],ensure_ascii=False,sort_keys=True)
    # Static pages are written within a disposable copy; do not delete source files.
    g.mkdir(exist_ok=True)
    if temporary_copy:
        keep={photo_path(k,n,r['gearPhoto']) for k in ('camera','lens') for n,r in data_index(d,k).items() if r.get('gearPhoto')}
        for path in (g/'photos').glob('*/*'):
            if path.is_file() and path.relative_to(g).as_posix() not in keep and re.fullmatch(r'photos/(camera|lens)/[a-z0-9-]+[.](jpg|png|webp)',path.relative_to(g).as_posix()):path.unlink()
    (g/'studio-comparison.css').write_text(CSS+CHARTCSS+USECSS,encoding='utf-8')
    for k,idxname in [('camera','cameras.html'),('lens','lenses.html')]:
        idx=data_index(d,k);entries=[]
        for n,r in sorted(idx.items()):
            p=modelpath(k,n)
            if r.get('gearPhoto') and not (g/photo_path(k,n,r['gearPhoto'])).is_file():raise ValueError('ไม่พบรูปภาพ '+n)
            body=photos(k,p,[(n,r)])+table(['ข้อมูล','ค่า'],[[e(lbl),value(r.get(key))] for key,lbl in FIELDS[k]])+'<p>'+src(r.get('source'))+'</p><h2>ผลทดสอบเดิม</h2>'+lab_section(d,k,n)+spec_sections(d,k,n)
            related=[pairpath(k,*ab) for ab in d['pairs'].get(k+'Pairs',[]) if n in ab];body+='<h2>หน้าเปรียบเทียบที่เกี่ยวข้อง</h2>'+(''.join('<p>'+link(p,pairpath(k,*ab),' vs '.join(ab))+'</p>' for ab in d['pairs'].get(k+'Pairs',[]) if n in ab) if related else '<p>ยังไม่มีคู่ที่เผยแพร่</p>')
            if k=='camera':body+=profile_table(d,[n])
            elif r.get('optical107'):body+=optics([n],[r])
            body+='<p class="info160">'+link(p,'kit.html','ลองจับคู่กล้องและเลนส์').replace('kit.html','kit.html#'+k+'='+slug(n))+' · '+link(p,idxname,'เปิดดูรุ่นอื่นในฐานข้อมูล')+'</p>'+more160(k,[r])+reading([(n,r)])
            if k=='camera':
                data=factors(d,n)
                body+='<h2>คะแนนตามงานและความครบถ้วน</h2>'+table(['ลักษณะงาน','คะแนน / 100','ข้อมูลพร้อม'],[[title,score_text(use_score(data,w)),str(len(set(data)&set(w)))+' / '+str(len(w))] for title,w,_ in USES])+'<p>'+link(p,PICK,'ดูเกณฑ์และคะแนนย่อย')+'</p>' if d['pairs'].get('showScores',True) else ''
            body+='<p>ข้อมูลเดิมยังไม่ได้ตรวจสอบซ้ำทุกช่อง</p>'
            page(g,p,n+' — สเปกและข้อมูล','ข้อมูล '+n+' จากฐานข้อมูล GearLab พร้อมแหล่งอ้างอิง',body);urls.append(p);generated.append(p);entries.append('<li>'+link(idxname,p,n)+'</li>')
        page(g,idxname,'ฐานข้อมูล'+('กล้อง' if k=='camera' else 'เลนส์'),f'ค้นหาข้อมูล {len(idx)} รุ่น',collections160(g,d,k,idx,idxname,urls,generated)+index160(k,idx,idxname));urls.append(idxname)
        for a,b in d['pairs'].get(k+'Pairs',[]):
            p=pairpath(k,a,b)
            if cache:
                records=[[idx[n],d[k+'Lab']['records'].get(n),d['features']['records'].get(n)] for n in (a,b)]
                sig=hashlib.sha256((common+json.dumps([k,records],sort_keys=True,ensure_ascii=False)).encode()).hexdigest()
                cached=cache/(sig+'.html')
                if cached.is_file() and cached.with_suffix('.sha').is_file() and sha(cached)==cached.with_suffix('.sha').read_text():
                    (g/p).parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(cached,g/p);reused.add(p)
            if p not in reused:
                p,body=compare(d,k,a,b);page(g,p,a+' vs '+b,'เปรียบเทียบสเปก ฟีเจอร์ และข้อมูลผลทดสอบของ '+a+' กับ '+b,body)
            urls.append(p);generated.append(p);pairlinks.append((p,a+' vs '+b))
    page(g,PICK,'เลือกกล้องตามงานที่ถ่าย','ค้นหาจากกล้อง '+str(len(data_index(d,'camera')))+' รุ่น แล้วเลือกงานและฟีเจอร์ที่ต้องการเพื่อดูอันดับ',picker(d));urls.append(PICK);generated.append(PICK)
    page(g,'comparisons.html','คลังคู่เปรียบเทียบ','เลือกประเภทหรือค้นหาจากชื่อรุ่น',pair_shelf(d,'comparisons.html'));urls.append('comparisons.html')
    page(g,'index.html','GearLab · เปรียบเทียบกล้องและเลนส์','GearLab เป็นส่วนหนึ่งของบล็อก Online2Easy ช่วยคุณเทียบสเปกและผลทดสอบ พร้อมอ่านประสบการณ์ใช้งานจริงจากบทความ เพื่อเลือกกล้องและเลนส์ให้เหมาะกับงานที่ถ่าย',home160(d));urls+=['index.html','mounts.html','finder.html']
    page(g,'kit.html','จับคู่กล้องและเลนส์','ลองตรวจระยะหน้าแปลน น้ำหนัก และมุมรับภาพก่อนเลือกอะแดปเตอร์',kit160(d,g));urls.append('kit.html');generated.append('kit.html')
    write(g/'article-links.json',article_index(d))
    generated.append('article-links.json')
    fresh=[p for p in urls if p not in reused]
    theme109(g,fresh)
    seo160(g,fresh)
    if cache:
        for k in ('camera','lens'):
            idx=data_index(d,k)
            for a,b in d['pairs'].get(k+'Pairs',[]):
                p=pairpath(k,a,b)
                if p in reused:continue
                records=[[idx[n],d[k+'Lab']['records'].get(n),d['features']['records'].get(n)] for n in (a,b)]
                sig=hashlib.sha256((common+json.dumps([k,records],sort_keys=True,ensure_ascii=False)).encode()).hexdigest()
                cached=cache/(sig+'.html');shutil.copyfile(g/p,cached);cached.with_suffix('.sha').write_text(sha(cached))
    generated.append("online2easy.css")
    # Remove only generated pages previously listed in the sitemap and no longer present.
    old=[]
    if (g/'sitemap.xml').exists():
        old=[x.text[len(BASE):] for x in ET.parse(g/'sitemap.xml').iter('{'+NS+'}loc') if x.text and x.text.startswith(BASE)]
    removed=[]
    for p in set(old)-set(urls):
        if re.fullmatch(r'(?:collections/|models/(?:camera|lens)/|compare/(?:lens/)?)[a-z0-9-]+\.html',p):
            f=g/p
            if f.is_file():f.unlink();removed.append('gearlab/'+p)
    ET.register_namespace('',NS);tree=ET.Element('{'+NS+'}urlset')
    for p in sorted(set(urls)):
        if not (g/p).is_file():raise ValueError('sitemap target missing: '+p)
        ET.SubElement(ET.SubElement(tree,'{'+NS+'}url'),'{'+NS+'}loc').text=BASE+p
    ET.ElementTree(tree).write(g/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    # Keep the deployed Blogger version and module loader compatible.
    old_release=read(g/'release.json')
    tracked=set(old_release.get('sha256',{}))
    tracked={p for p in tracked if not p.startswith(('gearlab/collections/','gearlab/models/','gearlab/compare/'))}
    tracked={p for p in tracked if not p.startswith('gearlab/photos/')}
    tracked.update(f.relative_to(root).as_posix() for f in (g/'photos').rglob('*') if f.is_file())
    tracked|={'gearlab/'+p for p in generated+['comparisons.html','studio-comparison.css']}
    tracked.update('gearlab/'+p for p in urls)
    digests={p:sha(root/p) for p in sorted(tracked)}
    receipt=dict(old_release,studioVersion=VERSION,cameraCount=len(data_index(d,'camera')),lensCount=len(data_index(d,'lens')),cameraLabRecordCount=len(d['cameraLab']['records']),pairCount=len(pairlinks),sitemapCount=len(set(urls)),sha256=digests)
    write(g/'release.json',receipt)
    if write_script:
        target=root/'scripts/build_gearlab.py';target.parent.mkdir(exist_ok=True)
        if Path(__file__).resolve()!=target.resolve():shutil.copyfile(__file__,target)
    return {'reusedPairs':len(reused),'cameras':receipt['cameraCount'],'lenses':receipt['lensCount'],'pairs':len(pairlinks),'urls':len(set(urls)),'warnings':warnings,'removed':removed}
if __name__=='__main__':
    import sys
    result=build(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1],write_script=False)
    print(json.dumps(result,ensure_ascii=False,indent=2))
