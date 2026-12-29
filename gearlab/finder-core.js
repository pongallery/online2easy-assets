export const name = c => c.brand+' '+c.model;
export const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const finite = x => typeof x==='number' && Number.isFinite(x);
export const modes = {
 general:{label:'ทั่วไป', explanation:'เรียงตามชื่อรุ่น ไม่จัดอันดับความเหมาะสมโดยไม่มีข้อมูลพอ'},
 portrait:{label:'ภาพบุคคล',field:'color',unit:'bits',explanation:'เรียง Color depth จากผลวัดเซนเซอร์เดิม ไม่ใช่คะแนนสีผิวหรือโบเก้'},
 landscape:{label:'วิว / ภูมิทัศน์',field:'dr',unit:'EV',explanation:'เรียง Dynamic range จากผลทดสอบเซนเซอร์เดิม ไม่รวมคุณภาพเลนส์'},
 night:{label:'กลางคืน / เวที',field:'iso',unit:'ISO',explanation:'เรียง Low-light ISO จากผลทดสอบเดิม ไม่ใช่ค่า ISO สูงสุดของกล้องหรือผลทดสอบที่ ISO 12000'},
 travel:{label:'ท่องเที่ยว / Street',explanation:'ใช้ตัวกรองชนิดกล้องและเมาท์ ไม่จัดอันดับความเบาเพราะยังไม่มีน้ำหนักครบ'},
 video:{label:'วิดีโอ',explanation:'เรียงความละเอียดสูงสุดและเฟรมเรตที่ความละเอียดนั้น ไม่ใช่คะแนนคุณภาพวิดีโอหรือ bitrate'},
 manual:{label:'เลนส์มือหมุน',explanation:'เรียงจากพื้นที่ทางเรขาคณิตของเมาท์ (ถ้าเลือกเลนส์) และจำนวนฟีเจอร์ที่ยืนยันว่ามี ไม่ใช่การรับประกันความเข้ากันได้'}
};
const bodyMap={'Canon EF / EF-S':'efs','Canon EF':'ef','Nikon F':'f','Four Thirds':'ft','Pentax K':'k','Sony E':'e','Sony E / FE':'e','Micro Four Thirds':'mft','Canon RF':'rf','Canon EF-M':'efm','Fujifilm X':'x','Nikon Z':'z'};
export function mountFit(c,lens, mounts){
 if(!lens)return null;
 const a=mounts.find(x=>x.id===lens), b=mounts.find(x=>x.id===bodyMap[c.mount]);
 if(!a||!b)return {code:'unknown',label:'ไม่ทราบระยะเมาท์'};
 const gap=Math.round((a.ffd-b.ffd)*100)/100;
 if(a.id==='efs'&&b.id==='ef')return {code:'no',gap,label:'EF-S → EF: ไม่ควรติดโดยตรง'};
 if(a.id===b.id)return {code:'same',gap,label:'เมาท์เดียวกัน ต้องตรวจรุ่นย่อย'};
 if(a.id==='ef'&&b.id==='efs')return {code:'same',gap,label:'EF บนบอดี้ Canon EF/EF-S: ตรวจเลนส์รายรุ่น'};
 if(gap>0)return {code:'space',gap,label:'มีพื้นที่ '+gap.toFixed(2)+' มม. สำหรับอะแดปเตอร์ทางเรขาคณิต'};
 if(gap===0)return {code:'equal',gap,label:'ระยะเท่ากัน ต้องตรวจคู่เมาท์เฉพาะ'};
 return {code:'no',gap,label:'อะแดปเตอร์ทั่วไปไม่รักษาอินฟินิตี้ ('+gap.toFixed(2)+' มม.)'};
}
export function find(cameras,labs,features,mounts,criteria,prices={}){
 const q=(criteria.query||'').trim().toLowerCase(), mode=modes[criteria.mode] ? criteria.mode:'general';
 const budget=finite(criteria.budget)&&criteria.budget>0?criteria.budget:null;
 const results=[];
 for(const c of cameras){
  const n=name(c), f=features[n]||{}, l=labs[n]||{}, p=prices[n], fit=mountFit(c,criteria.lens,mounts);
  if(q&&!q.split(/\s+/).every(word=>n.toLowerCase().includes(word)))continue;
  if(criteria.brand&&c.brand!==criteria.brand||criteria.sensor&&c.sensor!==criteria.sensor||criteria.type&&c.type!==criteria.type)continue;
  let unknown=[], excluded=false;
  for(const k of ['peaking','evf','ibis']){
   if(!criteria[k])continue;
   const v=f[k]?.value;
   if(v===false||(k==='evf'&&c.type==='DSLR'&&v!==true)){excluded=true;break;}
   if(v!==true)unknown.push(k);
  }
  if(excluded)continue;
  if(criteria.lens){if(fit.code==='no')continue;if(['equal','unknown'].includes(fit.code))unknown.push('mount');}
  if(budget!==null){if(!finite(p))unknown.push('price');else if(p>budget)continue;}
  let rank=null, label='ไม่มีข้อมูลสำหรับเกณฑ์นี้';
  if(modes[mode].field){const d=l.lab?.[modes[mode].field];if(finite(d)){rank=d;label=d+' '+modes[mode].unit;}}
  else if(mode==='video'){const v=f.video?.value;if(v&&finite(v.height)&&finite(v.fps)){rank=v.height*1000+v.fps;label=(v.height===2160?'4K':v.height+'p')+' / '+v.fps+' fps';}}
  else if(mode==='manual'){let known=['peaking','evf','ibis'].filter(k=>f[k]?.value===true).length;rank=known+(fit&&['space','same'].includes(fit.code)?10:0);label=known+' ฟีเจอร์ยืนยันว่ามี';if(!known&&!fit)rank=null;}
  else label='พิจารณาจากตัวกรอง';
  results.push({c,n,f,l,price:finite(p)?p:null,fit,rank,label,unknown});
 }
 results.sort((a,b)=>Number(a.unknown.length>0)-Number(b.unknown.length>0)||(b.rank??-Infinity)-(a.rank??-Infinity)||a.n.localeCompare(b.n));
 return {confirmed:results.filter(r=>!r.unknown.length),pending:results.filter(r=>r.unknown.length)};
}
