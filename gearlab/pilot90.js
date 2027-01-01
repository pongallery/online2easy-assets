/* GearLab pilot. Loaded on selected pages only. No requests before opt-in. */
(()=>{
'use strict';
const id=document.currentScript.dataset.measurement,base='/online2easy-assets/gearlab/',host='pongallery.github.io';
if(location.protocol!=='https:'||location.hostname!==host||!location.pathname.startsWith(base)||!/^G-[A-Z0-9]{6,16}$/.test(id)||window.__o2pilot)return;
window.__o2pilot=true;
const $=s=>document.getElementById(s),key='o2-optin-v1-'+id,day=86400000;
let choice='',on=false,timer,last='',when=0;
try{const x=JSON.parse(localStorage.getItem(key));if(x&&x.until>Date.now())choice=x.choice}catch{}
const panel=document.createElement('aside'),settings=document.createElement('button');
settings.textContent='ตั้งค่าสถิติการใช้งาน';settings.style.cssText='display:block;margin:16px auto;padding:8px 14px;cursor:pointer';
panel.style.cssText='margin:12px auto;padding:16px;max-width:800px;background:#fff;color:#172c39;border:1px solid #c4d8d3;border-radius:12px;font:15px/1.65 system-ui';
panel.innerHTML='<b>ช่วยปรับปรุง GearLab</b><p>ถ้าอนุญาต เราจะใช้ Google Analytics 4 และคุกกี้เพื่อดูหน้าที่เปิด การเลือกกล้องและเลนส์ และเครื่องมือที่ใช้ Google จะได้รับข้อมูลการใช้งานและข้อมูลทางเทคนิคของอุปกรณ์ ไม่ส่งข้อความที่พิมพ์ค้นหาหรือราคาที่กรอก ใช้งานได้เหมือนเดิมหากปฏิเสธ เปลี่ยนใจได้ที่ท้ายหน้า จดจำตัวเลือกบนอุปกรณ์นี้ 90 วัน</p><a style="color:#006459" href="https://policies.google.com/privacy?hl=th" target="_blank" rel="noopener">นโยบายของ Google</a> ';
document.body.append(settings);const main=document.querySelector('main')||document.body;main.prepend(panel);
function consent(v){
 choice=v;panel.hidden=true;
 try{localStorage.setItem(key,JSON.stringify({choice:v,until:Date.now()+90*day}))}catch{}
 if(v==='yes')start();else if(on){on=false;window['ga-disable-'+id]=true;clearTimeout(timer);location.reload()}
}
for(const [text,v] of [['ไม่อนุญาต','no'],['อนุญาต','yes']]){
 const b=document.createElement('button');b.type='button';b.textContent=text;b.style.cssText='margin:5px;padding:9px 15px;background:#e4f2ef;color:#143c39;border:1px solid #799b96;border-radius:8px;cursor:pointer';b.onclick=()=>consent(v);panel.append(b)
}
settings.onclick=()=>{panel.hidden=false;panel.scrollIntoView?.({block:'center'});panel.querySelector('button').focus()};
panel.hidden=choice==='yes'||choice==='no';
function start(){
 if(on)return;on=true;
 window.dataLayer=window.dataLayer||[];
 function tag(){window.dataLayer.push(arguments)}
 tag('consent','default',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
 tag('js',new Date());
 const page=location.pathname.slice(base.length)||'index.html';
 const options={allow_google_signals:false,allow_ad_personalization_signals:false,page_location:location.origin+location.pathname,page_referrer:'',cookie_path:base,cookie_domain:'none',cookie_expires:7776000};
 try{const u=new URL(document.referrer);if([host,'online2hobby.blogspot.com','www.google.com','www.google.co.th'].includes(u.hostname))options.page_referrer=u.origin+'/'}catch{}
 const code=new URLSearchParams(location.search).get('gl');
 if(['night','adapter','used'].includes(code)){options.campaign_source='online2easy';options.campaign_medium='blog';options.campaign_name='gear90';options.campaign_content=code}
 tag('config',id,options);
 const js=document.createElement('script');js.async=true;js.src='https://www.googletagmanager.com/gtag/js?id='+id;js.referrerPolicy='no-referrer';document.head.append(js);
 function emit(name,params={}){
  if(!on)return;
  const k=name+JSON.stringify(params);if(k===last&&Date.now()-when<2500)return;
  last=k;when=Date.now();tag('event',name,{send_to:id,tool_page:page.slice(0,95),...params})
 }
 function slug(v){return v.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,88)}
 document.addEventListener('change',ev=>{
  const x=ev.target;
  if(x.closest('#slots10')&&x.tagName==='SELECT'){
   clearTimeout(timer);timer=setTimeout(()=>{
    const list=Array.from(document.querySelectorAll('#slots10 select'),s=>s.value).filter(Boolean);
    if(list.length<2||list.length>4||new Set(list).size!==list.length)return;
    const p={gear_type:$('kind10').value,gear_count:list.length};list.map(slug).sort().forEach((v,i)=>p['model_'+(i+1)]=v);
    if(list.length===2)p.gear_pair=(p.model_1+' vs '+p.model_2).slice(0,100);
    emit('gl_compare',p)
   },900);
  }else if(['lens','body'].includes(x.id)&&$('mount-gap')&&$('lens').value&&$('body').value){
   clearTimeout(timer);timer=setTimeout(()=>emit('gl_mount',{mount_pair:slug($('lens').value)+'-to-'+slug($('body').value)}),650)
  }else if(['mode','type','sensor','brand','lens'].includes(x.id)&&x.closest('#filters')&&x.tagName==='SELECT')emit('gl_filter',{filter_name:x.id,filter_option:slug(x.value)||'all'});
  else if(['rawPoint','rawType','sensor10','end10','mag10'].includes(x.id))emit('gl_chart',{control:x.id})
 });
 document.addEventListener('click',ev=>{
  const a=ev.target.closest('a[href]');if(!a)return;
  const u=new URL(a.href,location.href);
  if(u.hostname==='online2hobby.blogspot.com'&&/^\/20\d\d\/\d\d\//.test(u.pathname))emit('gl_article',{article_path:u.pathname.slice(0,95)});
  if(u.origin===location.origin&&u.pathname.startsWith(base+'models/'))emit('gl_model',{model_1:slug(u.pathname.split('/').pop().replace(/\.html$/,''))})
 },true)
}
if(choice==='yes')start()
})();
