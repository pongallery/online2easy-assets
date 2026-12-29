from pathlib import Path
import json,re,html,hashlib,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]; G=ROOT/'gearlab'; BASE='https://pongallery.github.io/online2easy-assets/gearlab/'
def read(p,k):
 j=json.loads((ROOT/p).read_text()); assert j['schemaVersion']==1; return j[k]
def e(x):return html.escape(str(x if x is not None else 'N/A'),quote=True)
def slug(x):return re.sub(r'[^a-z0-9]+','-',x.lower()).strip('-')
def name(r):return r['brand']+' '+r['model']
def link(p,t):return f'<a href="{e(BASE+p)}">{e(t)}</a>'
def source(u):return f'<a href="{e(u)}" rel="noopener noreferrer">แหล่งข้อมูล</a>' if isinstance(u,str) and u.startswith('https://') else 'ไม่มีแหล่งอ้างอิงในฐานข้อมูล'
def table(rows):return '<div style="overflow-x:auto"><table><tbody>'+''.join('<tr>'+''.join(f'<td>{x}</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table></div>'
def page(p,t,d,b):
 url=BASE+p; f=G/p; f.parent.mkdir(parents=True,exist_ok=True); f.write_text(f'<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(t)} | Online2Easy GearLab</title><meta name="description" content="{e(d)}"><link rel="canonical" href="{e(url)}"><meta property="og:title" content="{e(t)}"><meta property="og:description" content="{e(d)}"><meta property="og:url" content="{e(url)}"><link rel="stylesheet" href="{BASE}style.css"></head><body><nav>{link("index.html","GearLab")} · <a href="https://online2hobby.blogspot.com/">Online2Easy</a> · {link("mounts.html","ตรวจสอบเมาท์")}</nav><main><h1>{e(t)}</h1><p>{e(d)}</p>{b}</main><footer>Online2Easy · {link("index.html","กลับสู่ฐานข้อมูล")}</footer></body></html>',encoding='utf-8')
C=read('v1/data/cameras.json','cameras'); L=read('v2/data/lenses.json','lenses'); lab=read('v2/data/camera-lab-tests.json','records'); config=json.loads((G/'seo-pairs.json').read_text()); urls=[]; generated=[]
fields={'camera':[('ปีเปิดตัว','year'),('ประเภท','type'),('เซนเซอร์','sensor'),('ความละเอียด MP','mp'),('เมาท์','mount')],'lens':[('เมาท์','mount'),('ระยะโฟกัส','focal'),('รูรับแสง','aperture'),('ระบบโฟกัส','focus')]}; metrics=[('DXOMARK Sensor Score','overall'),('Color depth (bits)','color'),('Dynamic range (EV)','dr'),('Low-light ISO','iso')]
for kind,records,index in [('camera',C,'cameras.html'),('lens',L,'lenses.html')]:
 seen=set(); entries=[]
 for r in sorted(records,key=name):
  n=name(r); s=slug(n); assert s and s not in seen, 'duplicate slug '+s; seen.add(s); p=f'models/{kind}/{s}.html'; entries.append(link(p,n)); rows=[[e(t),e(r.get(k))] for t,k in fields[kind]]; b=table(rows)+'<p>'+source(r.get('source'))+'</p>'
  lr=lab.get(n,{}) if kind=='camera' else {}; values=lr.get('lab',{})
  if values:b+='<h2>ผลทดสอบเซนเซอร์</h2>'+table([[e(t),e(values.get(k))] for t,k in metrics])+'<p>'+source(lr.get('source'))+'</p>'
  else:b+='<p>ยังไม่มีผลทดสอบในฐานข้อมูล GearLab สำหรับรุ่นนี้</p>'
  b+='<p>ข้อมูลจากฐานข้อมูลเดิม ยังไม่ได้ตรวจสอบซ้ำทุกช่อง ไม่ใช่ผลทดสอบของ Online2Easy</p><p>'+link(index,'ดูรุ่นอื่น')+'</p>'
  page(p,n+' สเปกและข้อมูล','ข้อมูล '+n+' จากฐานข้อมูล GearLab',b); urls.append(p); generated.append(p)
 page(index,'ฐานข้อมูล'+('กล้อง' if kind=='camera' else 'เลนส์'),f'ค้นหาข้อมูล {len(records)} รุ่น พร้อมลิงก์หน้ารายรุ่น','<ul>'+''.join('<li>'+x+'</li>' for x in entries)+'</ul>'); urls.append(index)
lookup={name(x):x for x in C}; pairlinks=[]; seen=set()
for a,b in config['cameraPairs']:
 assert a!=b and a in lookup and b in lookup; key=tuple(sorted((a,b))); assert key not in seen; seen.add(key)
 la,lb=lab.get(a,{}),lab.get(b,{}); va,vb=la.get('lab',{}),lb.get('lab',{}); assert all(isinstance(va.get(k),(int,float)) and isinstance(vb.get(k),(int,float)) for _,k in metrics), 'missing comparable data'; p='compare/'+slug(a)+'-vs-'+slug(b)+'.html'; rows=[['รายการ',e(a),e(b)]]+[[e(t),e(lookup[a].get(k)),e(lookup[b].get(k))] for t,k in fields['camera']]+[[e(t),e(va[k]),e(vb[k])] for t,k in metrics]; body=table(rows)+'<p>'+source(la.get('source'))+' · '+source(lb.get('source'))+'</p><p>คะแนนเซนเซอร์ไม่ใช่คะแนนรวมกล้อง ข้อมูลสเปกเดิมยังไม่ได้ตรวจสอบซ้ำทุกช่อง</p><p>'+link('models/camera/'+slug(a)+'.html',a)+' · '+link('models/camera/'+slug(b)+'.html',b)+'</p>'; page(p,a+' vs '+b,'เปรียบเทียบสเปกและผลทดสอบเซนเซอร์ '+a+' กับ '+b,body); urls.append(p); generated.append(p); pairlinks.append(link(p,a+' vs '+b))
page('index.html','GearLab ฐานข้อมูลและเปรียบเทียบกล้อง เลนส์','คลังข้อมูลกล้อง เลนส์ และผลทดสอบ','<ul><li>'+link('cameras.html',f'กล้อง {len(C)} รุ่น')+'</li><li>'+link('lenses.html',f'เลนส์ {len(L)} รุ่น')+'</li><li>'+link('mounts.html','ตรวจสอบเมาท์และอะแดปเตอร์')+'</li><li>'+link('finder.html','Camera Finder — ค้นหากล้องตามงานถ่ายภาพ')+'</li></ul><h2>คู่เปรียบเทียบที่คัดเลือก</h2><ul>'+''.join('<li>'+x+'</li>' for x in pairlinks)+'</ul><p><a href="https://online2hobby.blogspot.com/#o2-catalog">เปรียบเทียบแบบโต้ตอบ</a> · '+link('manager.html','จัดการฐานข้อมูล')+' · <a href="https://online2hobby.blogspot.com/#o2-system">ตรวจสอบสถานะระบบ</a></p>'); urls+=['index.html','mounts.html','finder.html']; ns='http://www.sitemaps.org/schemas/sitemap/0.9'; ET.register_namespace('',ns); tree=ET.Element('{'+ns+'}urlset');
for p in sorted(set(urls)): ET.SubElement(ET.SubElement(tree,'{'+ns+'}url'),'{'+ns+'}loc').text=BASE+p
ET.ElementTree(tree).write(G/'sitemap.xml',encoding='utf-8',xml_declaration=True)
print(f'{len(C)} cameras, {len(L)} lenses, {len(pairlinks)} pairs, {len(set(urls))} sitemap URLs')

# A build receipt, not a claim that the deployment or runtime has succeeded.
tracked=['v1/data/cameras.json','v2/data/lenses.json','v2/data/camera-lab-tests.json',
         'v2/data/lens-lab-tests.json','v2/manifest.json','v2/js/catalog-v9.5.2.js',
         'gearlab/index.html','gearlab/mounts.html','gearlab/mounts.json',
         'gearlab/mounts-v9.8.js','gearlab/style.css','gearlab/sitemap.xml',
         'gearlab/manager.html','gearlab/manager.js','gearlab/cameras.html','gearlab/lenses.html',
         'gearlab/finder.html','gearlab/finder.css','gearlab/finder.js','gearlab/finder-core.js','gearlab/finder-features.json']
tracked += ['gearlab/'+p for p in generated]
digests={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sorted(set(tracked))}
receipt={'schemaVersion':1,'release':'10.0','expectedTheme':'10.0',
         'manifestRelease':json.loads((ROOT/'v2/manifest.json').read_text())['release'],
         'comparisonModule':'js/catalog-v9.5.2.js','cameraCount':len(C),'lensCount':len(L),
         'cameraLabRecordCount':len(lab),'pairCount':len(pairlinks),'sitemapCount':len(set(urls)),
         'sha256':digests}
(G/'release.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
