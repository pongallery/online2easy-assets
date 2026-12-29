import {find,modes,name,slug} from './finder-core.js';
const $=id=>document.getElementById(id), form=$('filters'), selected=new Set();
let data, prices={};
try{const saved=JSON.parse(localStorage.getItem('o2-finder-prices-v1')||'{}');if(saved&&typeof saved==='object')prices=saved;}catch{}
const make=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
const attr=(e,kv)=>{Object.entries(kv).forEach(([k,v])=>e.setAttribute(k,v));return e};
function link(text,url){const e=make('a',text);e.href=url;return e}
function safeSource(parent,label,url){if(typeof url==='string'&&url.startsWith('https://'))parent.append(link(label,url));}
function options(id,values){for(const x of values){$(id).append(attr(make('option',x.label??x),{value:x.value??x}));}}
async function fetchJSON(path){const r=await fetch(path,{cache:'no-cache'});if(!r.ok)throw Error(path+' HTTP '+r.status);return r.json()}
function renderSelection(){
 $('shortlist').hidden=selected.size===0;$('selected').replaceChildren();$('pair').replaceChildren();
 for(const n of selected){const b=make('button',n+' ×');b.onclick=()=>{selected.delete(n);render()};$('selected').append(b)}
 if(selected.size===2){const names=[...selected];const pair=data.pairs.find(p=>names.every(n=>p.includes(n)));if(pair)$('pair').append(link('ดูหน้าเปรียบเทียบที่มีอยู่', 'compare/'+slug(pair[0])+'-vs-'+slug(pair[1])+'.html'));}
}
const fieldNames={peaking:'Focus Peaking',evf:'EVF',ibis:'IBIS',mount:'เมาท์',price:'ราคา'};
function card(r){
 const c=r.c, el=make('article',undefined,'panel camera-card'), top=make('div',undefined,'card-top'), title=make('div');
 title.append(make('h3',r.n),make('p',[c.year,c.type,c.sensor,c.mp+' MP',c.mount].join(' · '),'meta'));top.append(title);
 if(r.rank!==null){const metric=make('div',undefined,'metric');metric.append(make('small','ข้อมูลตามเกณฑ์ที่เลือก'),make('strong',r.label));top.append(metric)}
 else top.append(make('p',r.label,'muted'));
 el.append(top);
 const chips=make('div',undefined,'chips');
 for(const k of ['peaking','evf','ibis']){
  let v=r.f[k]?.value;if(k==='evf'&&c.type==='DSLR'&&v===undefined)v=false;
  chips.append(make('span',fieldNames[k]+': '+(v===true?'มี':v===false?(k==='evf'&&c.type==='DSLR'?'OVF / ไม่มี EVF':'ไม่มี'):'ไม่ทราบ'),'chip '+(v===true?'yes':v===false?'no':'unknown')));
 }
 const video=r.f.video?.value;chips.append(make('span','วิดีโอ: '+(video?(video.height===2160?'4K':video.height+'p')+' '+video.fps+' fps':'ไม่ทราบ'),'chip'));
 el.append(chips);
 if(r.fit)el.append(make('p',r.fit.label,'muted'));
 if(r.unknown.length)el.append(make('p','ต้องตรวจเพิ่ม: '+r.unknown.map(x=>fieldNames[x]).join(', '),'muted'));
 if(r.l.lab){const x=r.l.lab;el.append(make('p','ผลทดสอบเซนเซอร์เดิม: DR '+(x.dr??'N/A')+' EV · Color '+(x.color??'N/A')+' bits · Low-light ISO '+(x.iso??'N/A'),'meta'));}
 else el.append(make('p','ยังไม่มีผลทดสอบเซนเซอร์ในฐานข้อมูล','muted'));
 const actions=make('div',undefined,'card-actions');
 const select=attr(make('button',selected.has(r.n)?'เลือกแล้ว':'เลือกเปรียบเทียบ'),{'type':'button','aria-pressed':String(selected.has(r.n))});
 select.onclick=()=>{if(selected.has(r.n))selected.delete(r.n);else if(selected.size<2)selected.add(r.n);else {alert('เลือกไว้ได้สูงสุด 2 รุ่น กรุณานำรุ่นเดิมออกก่อน');return;}render()};
 const priceLabel=make('label','ราคาที่พบ (บาท)','price-label');const price=attr(make('input'),{type:'number',min:'0',step:'1',placeholder:'ไม่ทราบ','aria-label':'ราคาที่พบของ '+r.n});price.value=r.price??'';
 price.onchange=()=>{if(price.value!==''&&Number.isFinite(price.valueAsNumber)&&price.valueAsNumber>=0)prices[r.n]=price.valueAsNumber;else delete prices[r.n];try{localStorage.setItem('o2-finder-prices-v1',JSON.stringify(prices))}catch{}render()};
 priceLabel.append(price);actions.append(select,link('ดูข้อมูลรุ่น','models/camera/'+slug(r.n)+'.html'),priceLabel);el.append(actions);
 const sources=make('div',undefined,'sources');safeSource(sources,'สเปกเดิม',c.source);safeSource(sources,'ผลทดสอบเดิม',r.l.source);
 const seen=new Set();for(const [k,f] of Object.entries(r.f)){if(!seen.has(f.source)){safeSource(sources,k==='video'?'สเปกวิดีโอ':'สเปกฟีเจอร์',f.source);seen.add(f.source)}}
 if(sources.childNodes.length)el.append(sources);return el;
}
function render(){
 if(!data)return;const f=new FormData(form);
 const criteria=Object.fromEntries(f);criteria.budget=$('budget').valueAsNumber;
 const result=find(data.cameras,data.labs,data.features,data.mounts,criteria,prices);
 $('status').textContent='ตรงตัวกรอง '+result.confirmed.length+' รุ่น · ยังต้องตรวจเพิ่ม '+result.pending.length+' รุ่น · ฐานข้อมูล '+data.cameras.length+' รุ่น';
 $('method').textContent=modes[criteria.mode].explanation;
 $('confirmed').replaceChildren(...result.confirmed.map(card));$('pending').replaceChildren(...result.pending.map(card));$('pending-block').hidden=!result.pending.length;
 if(!result.confirmed.length)$('confirmed').append(make('p','ไม่พบรุ่นที่ยืนยันเงื่อนไขครบ ลองลดตัวกรองหรือดูรายการที่ยังต้องตรวจเพิ่ม','panel'));
 renderSelection();
}
form.addEventListener('input',render);form.addEventListener('reset',()=>setTimeout(render,0));
(async()=>{try{const [c,l,f,m,p]=await Promise.all([fetchJSON('../v1/data/cameras.json'),fetchJSON('../v2/data/camera-lab-tests.json'),fetchJSON('finder-features.json'),fetchJSON('mounts.json'),fetchJSON('seo-pairs.json')]);
 if(c.schemaVersion!==1||l.schemaVersion!==1||f.schemaVersion!==1||m.schemaVersion!==1||!Array.isArray(c.cameras)||!Array.isArray(m.mounts)||!Array.isArray(p.cameraPairs)||!l.records||!f.records)throw Error('รูปแบบข้อมูลไม่ถูกต้อง');
 data={cameras:c.cameras,labs:l.records,features:f.records,mounts:m.mounts,pairs:p.cameraPairs};for(const k of ['brand','type','sensor'])options(k,[...new Set(c.cameras.map(x=>x[k]))].sort());options('lens',m.mounts.map(x=>({value:x.id,label:x.name})));render();
 }catch(e){$('status').textContent='โหลดข้อมูลไม่สำเร็จ: '+e.message;$('confirmed').append(link('เปิดฐานข้อมูลสำรอง','cameras.html'));}})();
