(function(){'use strict';
const base='https://pongallery.github.io/online2easy-assets/';
const $=id=>document.getElementById(id);
const status=$('o2-catalog-note'),kind=$('o2-catalog-kind'),q=$('o2-catalog-q'),a=$('o2-compare-a'),b=$('o2-compare-b'),out=$('o2-catalog-output'),cmp=$('o2-compare-output');
let records=[],generation=0,labCache={},compareToken=0,profile='general';
const release='9.5.2';

function ensureStyles(){
 if(document.getElementById('o2-gearlab-styles')) return;
 const css=`
 #o2-compare-output .o2-score-number{font-size:clamp(42px,6vw,76px)!important;font-weight:800!important;line-height:1.1!important}
 #o2-compare-output .o2-score-card:first-child{border-top:5px solid #d66b36}
 #o2-compare-output .o2-score-card:last-child{border-top:5px solid #4389df}
 #o2-catalog-output{border-top:3px solid var(--o2-line);padding-top:26px;margin-top:36px!important}
 #o2-compare-output .o2-section-card{overflow-x:auto}

 #o2-compare-output,#o2-catalog-output{margin-top:14px}
 .o2-compare-shell,.o2-db-shell{border:1px solid var(--o2-line);background:linear-gradient(180deg,rgba(255,255,255,.02),rgba(255,255,255,0));border-radius:16px;padding:18px;margin:16px 0}
 .o2-compare-shell h3,.o2-db-shell h3{margin:0 0 8px;font-size:24px;line-height:1.35}
 .o2-compare-shell p,.o2-db-shell p{margin:0 0 10px;color:var(--o2-muted);line-height:1.7}
 .o2-hero-grid{display:grid;grid-template-columns:1.15fr .7fr 1.15fr;gap:16px;align-items:stretch;margin:12px 0 18px}
 .o2-score-card{border:1px solid var(--o2-line);border-radius:16px;padding:18px;background:rgba(255,255,255,.02)}
 .o2-score-card h4{margin:0;font-size:18px;line-height:1.4}
 .o2-score-card .o2-meta{margin-top:6px;font-size:13px;color:var(--o2-muted)}
 .o2-score-number{font-size:42px;line-height:1;font-weight:800;margin:10px 0 6px;color:var(--o2-accent)}
 .o2-score-label{font-size:13px;color:var(--o2-muted)}
 .o2-score-winner{display:inline-block;padding:5px 10px;border-radius:999px;background:rgba(214,107,54,.12);color:var(--o2-accent);font-size:12px;font-weight:700;margin-top:8px}
 .o2-vs{display:flex;align-items:center;justify-content:center;font-weight:800;font-size:24px;color:var(--o2-muted);border:1px dashed var(--o2-line);border-radius:16px;min-height:160px}
 .o2-summary-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:10px 0 18px}
 .o2-stat-mini{border:1px solid var(--o2-line);border-radius:12px;padding:12px;background:rgba(255,255,255,.02)}
 .o2-stat-mini strong{display:block;font-size:12px;color:var(--o2-muted);margin-bottom:8px}
 .o2-stat-mini span{font-size:24px;font-weight:800}
 .o2-divider{height:1px;background:var(--o2-line);margin:18px 0}
 .o2-section-card{border:1px solid var(--o2-line);border-radius:14px;padding:14px 14px 8px;margin:14px 0;background:rgba(255,255,255,.015)}
 .o2-section-card h4{margin:0 0 8px;font-size:20px}
 .o2-section-card p{font-size:14px;margin-bottom:10px}
 .o2-kicker{display:inline-block;padding:5px 10px;border-radius:999px;background:rgba(214,107,54,.12);color:var(--o2-accent);font-size:12px;font-weight:700;letter-spacing:.02em;margin-bottom:10px}
 .o2-pill{display:inline-block;padding:4px 9px;border:1px solid var(--o2-line);border-radius:999px;font-size:12px;color:var(--o2-muted);margin-right:6px;margin-top:4px}
 .o2-quick-list{margin:8px 0 0;padding-left:18px}
 .o2-quick-list li{margin:8px 0;color:var(--o2-ink)}
 .o2-profile-bar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:12px}
 .o2-profile-bar label{display:flex;gap:8px;align-items:center}
 .o2-profile-bar select{min-width:220px}
 .o2-progress-list{display:grid;gap:10px;margin:12px 0}
 .o2-progress-item{display:grid;grid-template-columns:minmax(140px,220px) 1fr;gap:12px;align-items:center}
 .o2-progress-label{font-weight:700;font-size:14px}
 .o2-bars{display:grid;gap:8px}
 .o2-bar-row{display:grid;grid-template-columns:22px 1fr auto;gap:8px;align-items:center}
 .o2-bar-track{height:12px;border-radius:999px;background:rgba(128,128,128,.18);overflow:hidden}
 .o2-bar-fill{height:100%;border-radius:999px}
 .o2-db-shell .o2-db-table{margin-top:8px}
 .o2-subtle-note{font-size:13px;color:var(--o2-muted)}
 @media (max-width:800px){.o2-hero-grid{grid-template-columns:1fr}.o2-vs{min-height:70px}.o2-summary-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.o2-progress-item{grid-template-columns:1fr}.o2-profile-bar{align-items:flex-start}}
 @media (max-width:480px){.o2-summary-grid{grid-template-columns:1fr}.o2-score-number{font-size:36px}}
 `;
 const st=document.createElement('style'); st.id='o2-gearlab-styles'; st.textContent=css; document.head.appendChild(st);
}
ensureStyles();

function name(x){return x.brand+' '+x.model}
function el(tag,txt,cls){const n=document.createElement(tag);if(txt!=null)n.textContent=txt;if(cls)n.className=cls;return n}
function clear(node){while(node.firstChild)node.removeChild(node.firstChild)}
function linkCell(cell,url,text='ดูแหล่งข้อมูล'){const a=document.createElement('a');a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=text;cell.append(a)}
function table(rows,headers){const t=document.createElement('table');t.className='o2-db-table';const h=t.createTHead().insertRow();headers.forEach(x=>{const c=document.createElement('th');c.scope='col';c.textContent=x;h.append(c)});const body=t.createTBody();rows.forEach(row=>{const tr=body.insertRow();row.forEach(x=>{const cell=tr.insertCell();if(typeof x==='object'&&x&&x.type==='link'){if(/^https:\/\//.test(x.href||''))linkCell(cell,x.href,x.text||'ดูแหล่งข้อมูล');else cell.textContent='—'} else if(typeof x==='string'&&/^https:\/\//.test(x)){linkCell(cell,x)} else cell.textContent=x==null?'—':String(x)})});return t}
const fields=()=>kind.value==='camera'?[['ปี','year'],['ประเภท','type'],['เซนเซอร์','sensor'],['MP','mp'],['เมาท์','mount'],['แหล่งข้อมูล','source']]:[['เมาท์','mount'],['ระยะโฟกัส','focal'],['รูรับแสง','aperture'],['โฟกัส','focus'],['แหล่งข้อมูล','source']];

function render(){
 const f=fields();
 const rows=records.filter(x=>[name(x),x.mount,x.sensor,x.focus,x.focal,x.year].join(' ').toLowerCase().includes(q.value.trim().toLowerCase())).map(x=>[name(x),...f.map(y=>x[y[1]])]);
 clear(out);
 const shell=el('div',null,'o2-db-shell');
 shell.append(el('div','รายการข้อมูลอุปกรณ์','o2-kicker'));
 shell.append(el('h3',kind.value==='camera'?'ฐานข้อมูลกล้องทั้งหมด':'ฐานข้อมูลเลนส์ทั้งหมด'));
 shell.append(el('p','ส่วนนี้เป็นรายการข้อมูลดิบสำหรับค้นหาและอ้างอิง แยกออกจากส่วนสรุปผลเปรียบเทียบด้านบน เพื่อให้อ่านง่ายขึ้น'));
 const note=el('div',rows.length+' รายการที่ตรงกับการค้นหา','o2-subtle-note'); shell.append(note);
 const wrap=el('div',null,'o2-db-scroll'); wrap.append(table(rows,['รุ่น',...f.map(y=>y[0])])); shell.append(wrap);
 out.append(shell);
}

const profiles={general:[40,20,20,20],portrait:[60,15,5,20],landscape:[75,5,5,15],wildlife:[20,35,40,5],video:[20,5,5,70],vintage:[70,0,0,30]};
const profileNames={general:'ทั่วไป',portrait:'Portrait',landscape:'Landscape',wildlife:'Wildlife',video:'Video',vintage:'Vintage (เซนเซอร์และวิดีโอเท่านั้น)'};
function valid(v){return typeof v==='number'&&Number.isFinite(v)&&v>=0}
function fmt(v,unit=''){return valid(v)?v+' '+unit:'N/A'}
function scores(r){const l=r.lab||{},s=r.spec||{};return [valid(l.overall)?Math.min(100,l.overall):null,valid(s.af)?Math.min(100,100*Math.log1p(s.af)/Math.log1p(200)):null,valid(s.fps)?Math.min(100,s.fps/12*100):null,valid(s.videoFps)?Math.min(100,s.videoFps/60*100):null]}
function weighted(v,w,other){let sum=0,coverage=0;v.forEach((x,i)=>{if(valid(x)&&valid(other[i])&&w[i]>0){sum+=x*w[i];coverage+=w[i]}});return [coverage?sum/coverage:null,coverage]}
async function lab(k){if(!labCache[k])labCache[k]=fetch(base+'v2/data/'+k+'-lab-tests.json',{credentials:'omit'}).then(r=>{if(!r.ok)throw Error('HTTP '+r.status);return r.json()}).then(j=>{if(j.schemaVersion!==1||!j.records)throw Error('schema');return j.records}).catch(e=>{delete labCache[k];throw e});return labCache[k]}

function sectionCard(title,txt){const card=el('section',null,'o2-section-card'); card.append(el('h4',title)); if(txt) card.append(el('p',txt)); (cmp.querySelector('.o2-compare-shell')||cmp).append(card); return card }
function summaryCard(record,score,coverage,role,isWinner){const card=el('div',null,'o2-score-card'); card.append(el('div',role,'o2-kicker')); card.append(el('h4',name(record))); const meta=el('div',record.year+' · '+(record.sensor||record.mount||'')+' · '+(record.type||record.focus||''),'o2-meta'); card.append(meta); const num=el('div', valid(score)?score.toFixed(1):'N/A','o2-score-number'); card.append(num); card.append(el('div', valid(score)?('คะแนนช่วยตัดสินใจจากข้อมูลร่วม · ความครบถ้วน '+coverage+'%'):'ยังไม่มีข้อมูลเพียงพอสำหรับคำนวณคะแนนรวม','o2-score-label')); if(isWinner) card.append(el('div','คะแนนรวมเด่นกว่าในการเปรียบเทียบคู่นี้','o2-score-winner')); return card; }
function miniStat(label,aValue,bValue,winner){const box=el('div',null,'o2-stat-mini'); box.append(el('strong',label)); const span=el('span',winner); box.append(span); const sub=el('div', (aValue||'N/A')+'  ·  '+(bValue||'N/A'),'o2-subtle-note'); box.append(sub); return box; }
function barCompare(items,valuesA,valuesB){const list=el('div',null,'o2-progress-list'); items.forEach((item,i)=>{const row=el('div',null,'o2-progress-item'); row.append(el('div',item,'o2-progress-label')); const bars=el('div',null,'o2-bars'); [['A',valuesA[i],'#d66b36'],['B',valuesB[i],'#4389df']].forEach(([label,val,color])=>{const br=el('div',null,'o2-bar-row'); br.append(el('span',label)); const track=el('div',null,'o2-bar-track'); const fill=el('div',null,'o2-bar-fill'); fill.style.width=(valid(val)?val:0)+'%'; fill.style.background=color; track.append(fill); br.append(track); br.append(el('span',valid(val)?val.toFixed(1):'N/A')); bars.append(br)}); row.append(bars); list.append(row)}); return list; }
function winnerText(aNum,bNum,greaterBetter=true){ if(!valid(aNum)&&!valid(bNum)) return 'N/A'; if(!valid(aNum)||!valid(bNum)) return 'ข้อมูลไม่ครบ'; if(aNum===bNum) return 'สูสี'; const aWins=greaterBetter ? aNum>bNum : aNum<bNum; return aWins ? 'A เด่น' : 'B เด่น'; }

async function advanced(x,y,token,k){
 clear(cmp);
 const shell=el('div',null,'o2-compare-shell'); cmp.append(shell);
 shell.append(el('div','Online2Easy GearLab · V'+release,'o2-kicker'));
 shell.append(el('h3','สรุปผลเปรียบเทียบเชิงลึก'));
 shell.append(el('p','แยกส่วนผลสรุปการเปรียบเทียบออกจากตารางข้อมูลด้านล่างอย่างชัดเจน เพื่อให้เห็นคะแนนรวมและจุดเด่นของแต่ละรุ่นได้ง่ายขึ้น'));
 const loading=el('p','กำลังโหลดผลทดสอบ…','o2-subtle-note'); shell.append(loading);
 let data;
 try{ data=await lab(k) }catch(e){ if(token===compareToken) loading.textContent='โหลดผลทดสอบไม่ได้: '+e.message; return; }
 if(token!==compareToken) return;
 loading.remove();
 const r=data[name(x)]||{}, t=data[name(y)]||{};

 if(k==='camera'){
  const w=profiles[profile], v=scores(r), z=scores(t), wa=weighted(v,w,z), wb=weighted(z,w,v);
  const hero=el('div',null,'o2-hero-grid');
  const aWin=wa[1]===100 && valid(wa[0]) && valid(wb[0]) && wa[0]>wb[0];
  const bWin=wb[1]===100 && valid(wb[0]) && valid(wa[0]) && wb[0]>wa[0];
  hero.append(summaryCard(x,wa[0],wa[1],'รุ่น A',aWin));
  hero.append(el('div','VS','o2-vs'));
  hero.append(summaryCard(y,wb[0],wb[1],'รุ่น B',bWin));
  shell.append(hero);

  const summaries=el('div',null,'o2-summary-grid');
  summaries.append(miniStat('เซนเซอร์ / DXOMARK', fmt((r.lab||{}).overall), fmt((t.lab||{}).overall), winnerText((r.lab||{}).overall,(t.lab||{}).overall)));
  summaries.append(miniStat('ถ่ายต่อเนื่อง', fmt((r.spec||{}).fps,'fps'), fmt((t.spec||{}).fps,'fps'), winnerText((r.spec||{}).fps,(t.spec||{}).fps)));
  summaries.append(miniStat('จำนวนจุด AF', fmt((r.spec||{}).af,'จุด'), fmt((t.spec||{}).af,'จุด'), winnerText((r.spec||{}).af,(t.spec||{}).af)));
  summaries.append(miniStat('วิดีโอ Full HD', fmt((r.spec||{}).videoFps,'fps'), fmt((t.spec||{}).videoFps,'fps'), winnerText((r.spec||{}).videoFps,(t.spec||{}).videoFps)));
  shell.append(summaries);

  const quick=sectionCard('จุดสรุปแบบเร็ว','ใช้สำหรับมองภาพรวมก่อนลงรายละเอียด');
  const ul=el('ul',null,'o2-quick-list');
  const bullets=[];
  if(aWin) bullets.push(name(x)+' ได้คะแนนรวมเด่นกว่าในโปรไฟล์ “'+profileNames[profile]+'”');
  if(bWin) bullets.push(name(y)+' ได้คะแนนรวมเด่นกว่าในโปรไฟล์ “'+profileNames[profile]+'”');
  const dxA=(r.lab||{}).overall, dxB=(t.lab||{}).overall; if(valid(dxA)&&valid(dxB)) bullets.push('ด้านเซนเซอร์: '+(winnerText(dxA,dxB)==='A เด่น'?name(x):winnerText(dxA,dxB)==='B เด่น'?name(y):'ทั้งคู่ใกล้เคียงกัน')+' ดูดีกว่า');
  const fpsA=(r.spec||{}).fps, fpsB=(t.spec||{}).fps; if(valid(fpsA)&&valid(fpsB)) bullets.push('ด้านความเร็วถ่ายต่อเนื่อง: '+(winnerText(fpsA,fpsB)==='A เด่น'?name(x):winnerText(fpsA,fpsB)==='B เด่น'?name(y):'สูสี'));
  const afA=(r.spec||{}).af, afB=(t.spec||{}).af; if(valid(afA)&&valid(afB)) bullets.push('ด้านจำนวนจุด AF (ตัวแทนสเปก): '+(winnerText(afA,afB)==='A เด่น'?name(x):winnerText(afA,afB)==='B เด่น'?name(y):'สูสี'));
  bullets.forEach(text=>ul.append(el('li',text))); quick.append(ul);

  const sc=sectionCard('คะแนนช่วยตัดสินใจ (สูตร GearLab รุ่นทดลอง)','คะแนนนี้เน้นการตัดสินใจเบื้องต้น ไม่ใช่คะแนนห้องแล็บรวม และไม่วัดความแม่น AF หรือคุณภาพวิดีโอจริง');
  const profileBar=el('div',null,'o2-profile-bar');
  const label=el('label','รูปแบบการใช้งาน '); const sel=el('select');
  Object.entries(profileNames).forEach(([k2,v2])=>sel.add(new Option(v2,k2))); sel.value=profile; label.append(sel); profileBar.append(label);
  const cov=el('span','ข้อมูลที่ใช้คำนวณเฉพาะรายการที่ทั้งคู่มีร่วมกัน','o2-pill'); profileBar.append(cov); shell.insertBefore(profileBar,hero);
  sel.onchange=()=>{profile=sel.value; compare()};
  sc.append(table([
    ['คะแนนจากข้อมูลร่วม',valid(wa[0])?wa[0].toFixed(1)+' / 100':'N/A',valid(wb[0])?wb[0].toFixed(1)+' / 100':'N/A'],
    ['น้ำหนักข้อมูลที่ใช้ร่วมกัน',wa[1]+'%',wb[1]+'%']
  ],['รายการ',name(x),name(y)]));
  sc.append(barCompare([
    'เซนเซอร์ (DXO) · '+w[0]+'%',
    'จำนวนจุด AF · '+w[1]+'%',
    'ถ่ายต่อเนื่อง · '+w[2]+'%',
    'Full HD fps · '+w[3]+'%'
  ],v,z));
  sc.append(el('p','สูตร: DXO จำกัดที่ 100; AF = 100 × ln(1+จุด)/ln(201); burst = fps/12 × 100; Full HD = fps/60 × 100 (จำกัดทุกค่าไว้ที่ 100) ใช้น้ำหนักเฉพาะข้อมูลที่ทั้งคู่มี ไม่จัดอันดับเมื่อข้อมูลไม่ครบหรือใช้เปรียบเทียบข้ามคู่','o2-subtle-note'));

  const labCard=sectionCard('ผลทดสอบเซนเซอร์ DXOMARK','ตัวเลขจากมาตรฐานเดียวกัน แสดงแยกจากคะแนน GearLab เพื่อไม่ให้สับสนว่าเป็นคะแนนคนละระบบ');
  labCard.append(table([
    ['Sensor score',fmt((r.lab||{}).overall),fmt((t.lab||{}).overall)],
    ['Color depth',fmt((r.lab||{}).color,'bits'),fmt((t.lab||{}).color,'bits')],
    ['Dynamic range',fmt((r.lab||{}).dr,'EV'),fmt((t.lab||{}).dr,'EV')],
    ['Low-light ISO',fmt((r.lab||{}).iso,'ISO'),fmt((t.lab||{}).iso,'ISO')],
    ['แหล่งทดสอบ',{type:'link',href:r.source||'',text:r.source?'ดูแหล่งข้อมูล':'—'},{type:'link',href:t.source||'',text:t.source?'ดูแหล่งข้อมูล':'—'}]
  ],['รายการ',name(x),name(y)]));

  const basic=sectionCard('สเปกพื้นฐาน');basic.append(table(fields().map(f=>[f[0],x[f[1]],y[f[1]]]),['รายการ',name(x),name(y)]));
  const specCard=sectionCard('การตั้งค่าและสเปกเพิ่มเติม','ตารางนี้ใช้ดูข้อมูลหลักของกล้อง โดยแยกออกจากรายการฐานข้อมูลด้านล่าง');
  specCard.append(table([
    ['ถ่ายต่อเนื่อง',fmt((r.spec||{}).fps,'fps'),fmt((t.spec||{}).fps,'fps')],
    ['จำนวนจุด AF (ต่างระบบ)',fmt((r.spec||{}).af,'จุด'),fmt((t.spec||{}).af,'จุด')],
    ['ISO ต่ำสุด',fmt((r.spec||{}).isoMin),fmt((t.spec||{}).isoMin)],
    ['ISO สูงสุดมาตรฐาน',fmt((r.spec||{}).isoMax),fmt((t.spec||{}).isoMax)],
    ['Full HD สูงสุด',fmt((r.spec||{}).videoFps,'fps'),fmt((t.spec||{}).videoFps,'fps')],
    ['พื้นที่ช่องมองภาพ',fmt((r.spec||{}).coverage,'%'),fmt((t.spec||{}).coverage,'%')],
    ['แหล่งสเปก',{type:'link',href:r.specSource||'',text:r.specSource?'ดูแหล่งข้อมูล':'—'},{type:'link',href:t.specSource||'',text:t.specSource?'ดูแหล่งข้อมูล':'—'}]
  ],['รายการ',name(x),name(y)]));
 } else {
  const shell2=shell;const basic=sectionCard('สเปกพื้นฐานเลนส์');basic.append(table(fields().map(f=>[f[0],x[f[1]],y[f[1]]]),['รายการ',name(x),name(y)]));
  const card=sectionCard('เปรียบเทียบเลนส์เชิงลึก','ส่วนนี้จะแสดงผลทดสอบเมื่อทั้งสองเลนส์มีข้อมูลจากเงื่อนไขทดสอบที่เทียบกันได้');
  card.append(table([
    ['ความคมกลางภาพ',fmt((r.lab||{}).center),fmt((t.lab||{}).center)],
    ['ความคมขอบภาพ',fmt((r.lab||{}).edge),fmt((t.lab||{}).edge)],
    ['ความคลาดสี',fmt((r.lab||{}).ca),fmt((t.lab||{}).ca)],
    ['Distortion (%)',fmt((r.lab||{}).distortion),fmt((t.lab||{}).distortion)],
    ['Vignetting (EV)',fmt((r.lab||{}).vignetting),fmt((t.lab||{}).vignetting)],
    ['Focus breathing (%)',fmt((r.lab||{}).breathing),fmt((t.lab||{}).breathing)],
    ['เงื่อนไขทดสอบ',(r.protocol||'—'),(t.protocol||'—')],
    ['แหล่งข้อมูล',{type:'link',href:r.source||'',text:r.source?'ดูแหล่งข้อมูล':'—'},{type:'link',href:t.source||'',text:t.source?'ดูแหล่งข้อมูล':'—'}]
  ],['รายการ',name(x),name(y)]));
  shell2.append(el('p', (r.protocol && r.protocol===t.protocol) ? 'มีรหัสเงื่อนไขทดสอบตรงกัน ควรอ่านผลควบคู่กับหมายเหตุของแหล่งอ้างอิง' : 'ยังไม่มีผลทดสอบที่เปรียบเทียบกันได้อย่างยุติธรรม จึงยังไม่คำนวณคะแนนรวมเลนส์','o2-subtle-note'));
 }
}

function compare(){
 const token=++compareToken,x=records[Number(a.value)],y=records[Number(b.value)];
 clear(cmp);
 if(x&&y&&a.value!==''&&b.value!=='') advanced(x,y,token,kind.value); else {
   const shell=el('div',null,'o2-compare-shell');
   shell.append(el('div','Online2Easy GearLab · V'+release,'o2-kicker'));
   shell.append(el('h3','สรุปผลเปรียบเทียบเชิงลึก'));
   shell.append(el('p','เลือกรุ่นที่ 1 และรุ่นที่ 2 เพื่อดูคะแนนรวม ผลทดสอบ และสรุปจุดเด่นแบบแยกส่วนอย่างชัดเจน'));
   cmp.append(shell);
 }
}

async function load(){
 const token=++generation; ++compareToken; records=[]; clear(out); clear(cmp);
 a.replaceChildren(new Option('เลือกรุ่น','')); b.replaceChildren(new Option('เลือกรุ่น',''));
 status.textContent='กำลังโหลด…';
 try{
  const k=kind.value==='camera'?'cameras':'lenses';
  const r=await fetch(base+(k==='cameras'?'v1':'v2')+'/data/'+k+'.json');
  if(!r.ok) throw Error('HTTP '+r.status);
  const j=await r.json();
  if(j.schemaVersion!==1 || !Array.isArray(j[k])) throw Error('รูปแบบข้อมูลไม่ถูกต้อง');
  if(token!==generation) return;
  records=j[k].filter(x=>typeof x.brand==='string' && typeof x.model==='string');
  records.forEach((x,i)=>{a.add(new Option(name(x),String(i))); b.add(new Option(name(x),String(i)))});
  status.textContent='GearLab V'+release+' · '+(records.length?'ข้อมูลจาก GitHub · '+records.length+' รุ่น':'ยังไม่มีข้อมูลเลนส์ที่ตรวจสอบแล้ว');
  render(); compare();
 } catch(e){ if(token===generation) status.textContent='โหลดไม่สำเร็จ: '+e.message }
}
kind.onchange=load; q.oninput=render; a.onchange=b.onchange=compare; load();
})();