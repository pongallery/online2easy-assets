(function(){'use strict';const $=id=>document.getElementById(id);const lens=$('lens'),body=$('body');lens.value='om';body.value='e';const status=$('mount-status'),gap=$('mount-gap'),detail=$('mount-detail'),example=$('mount-example');let data;function flange16(parent,a,b){
 let box=parent.querySelector('.flange16')
 if(!box){box=document.createElement('div');box.className='flange16';parent.append(box)}
 const d=+(a.ffd-b.ffd).toFixed(2),fmt=n=>n.toFixed(2),gap=(d>0?'+':'')+fmt(d)
 const S=423,K=3.1,L=S-a.ffd*K,B=S-b.ffd*K
 const ink='#1e3444',gold='#ba5b0b',blue='#1763a0',teal='#007b76',red='#b23043'
 const safe=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
 const line=(x,y,u,v,c,w=2,dash='none')=>'<path d="M'+x+' '+y+'L'+u+' '+v+'" stroke="'+c+'" stroke-width="'+w+'" stroke-dasharray="'+dash+'"/>'
 const txt=(x,y,s,c,size=21)=>'<text x="'+x+'" y="'+y+'" text-anchor="middle" font-size="'+size+'" font-weight="600" fill="'+c+'">'+s+'</text>'
 function arrow(x,u,y,c,label){
  let m=(x+u)/2
  return line(x,y,u,y,c,2.6)+'<path d="M'+x+' '+y+'l11 -5v10z M'+u+' '+y+'l-11 -5v10z" fill="'+c+'"/>'+'<rect x="'+(m-36)+'" y="'+(y-30)+'" width="72" height="24" rx="4" fill="#f6f9fa"/>'+txt(m,y-10,label,c,19)
 }
 function row(first){
  const m=first?a:b,X=first?L:B,slr=['ef','efs','fd','f','a','om','ft','k','m42','cy','md','lr'].includes(m.id)
  const P=Math.min(X,L),w=S-X,id=(parent.id||'kit')+(first?'A':'B')
  let svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 552 382" role="img" style="display:block;width:100%;height:auto" aria-label="'+safe(m.name)+' '+fmt(m.ffd)+' มม."><defs>'
  const grad=(n,cs)=>'<linearGradient id="'+id+n+'" x1="0" x2="0" y1="0" y2="1">'+cs.map((s,i)=>'<stop offset="'+i/(cs.length-1)+'" stop-color="'+s+'"/>').join('')+'</linearGradient>'
  svg+=grad('shell',['#374b58','#657886','#304553','#162c39','#374954'])+grad('steel',['#9babb5','#fff','#bbcbd4','#82969f','#e1e9ed'])+grad('glass',['#d3f3f5','#70b8cb','#e3fbfc','#8bbdcc'])+'</defs>'
  const fill=n=>'url(#'+id+n+')'
  const rect=(x,y,u,v,c,r=0)=>'<rect x="'+x+'" y="'+y+'" width="'+u+'" height="'+v+'" rx="'+r+'" fill="'+c+'"/>'
  const grooves=(x,n,step,y,h)=>Array.from({length:n},(_,i)=>line(x+i*step,y,x+i*step,y+h,'#0d2330',2)+line(x+i*step+1.6,y,x+i*step+1.6,y+h,'#91a2ab',.8)).join('')
  const mirror=slr&&m.id!=='a',M=S-68,T=181
  const body=fill('shell'),silver=fill('steel'),glass=fill('glass')
  const shape=(p,c)=>'<path d="'+p+'" fill="'+c+'"/>'
  svg+='<g stroke="'+ink+'" stroke-width="2" stroke-linejoin="round">'
  if(slr){
   svg+=rect(412,41,69,19,body,4)+grooves(417,12,5,43,14)
   svg+=shape('M'+X+' 103h14V81l-13 -8V60l30 -10 17 -25q4 -6 13 -6H398l20 27 54 9q16 2 16 17v208q0 24 -21 24H'+(X+48)+'l-25 -12v-32H'+X+'Z',body)
   svg+=rect(346,9,46,10,silver,1)+rect(342,7,54,4,ink)
   svg+=rect(476,55,23,48,'#233646',5)+rect(486,51,12,55,ink,4)
   svg+=rect(404,65,81,21,'#172938',4)+rect(469,66,12,19,glass,4)
   if(mirror){
    svg+=shape('M315 82L327 54 354 32 400 46 407 87 377 95H321Z',glass)
    svg+=line(327,54,399,46,'#e9ffff',1.6)+rect(315,99,83,6,silver,1)
   }
  }else{
   svg+=rect(416,63,55,14,body,3)+grooves(421,9,5,65,10)
   svg+=shape('M'+X+' 104h12V83l15 -7H468q12 0 12 14v175q0 17 -15 17H'+(X+25)+'l-13 -10v-13H'+X+'Z',body)
   svg+=rect(445,83,47,30,'#142838',5)+rect(480,79,14,38,ink,3)+rect(452,89,16,18,glass,2)
  }
  const back=slr?488:480
  svg+=rect(back-4,132,13,132,silver,3)+rect(back+3,135,7,126,ink,2)
  svg+=rect(451,130,13,101,'#7a998e',2)+rect(453,150,9,40,ink,2)
  svg+=rect(X,103,10,157,silver,2)+rect(X+10,108,7,147,'#1a2a34',1)
  svg+=shape('M'+X+' 122h24l8 10H427v98H'+(X+32)+'l-8 10H'+X+'Z','#f9fcfc')
  if(mirror)svg+=shape('M321 134v-26h73v26','#f9fcfc')
  svg+=rect(S+4,132,10,98,ink,2)+rect(S-3,144,6,74,'#28c7bd',1)
  svg+='</g>'
  if(mirror){
    svg+=line(M-40,T+40,M+40,T-40,'#536c7b',6)+line(M-42,T+38,M+38,T-42,'#c2e4f2',2)
    svg+='<circle cx="'+(M+40)+'" cy="'+(T-40)+'" r="5" fill="'+ink+'"/>'
  }
  svg+=line(S+15,T,513,T,teal,1.4)+line(513,T,513,123,teal,1.4)
  if(X>L){
   svg+=rect(L,104,X-L,154,teal)+rect(L,107,X-L,148,'#b6e4e0')+rect(L,123,X-L,116,'#f7ffff')
   svg+=line(L,123,X,123,teal)+line(L,239,X,239,teal)
   for(let z=L+4;z<X-6;z+=8)svg+=line(z,121,z+5,108,teal,1)+line(z,254,z+5,241,teal,1)
   if(X-L>60)svg+=txt((X+L)/2,169,fmt(d),teal,18)
  }
  svg+='<g transform="translate(' +P+' 181) scale(1 1.34) translate(0 -149)" stroke="'+ink+'" stroke-width="1.8" stroke-linejoin="round">'
  svg+='<path d="M-232 79h37l5 -5h42l5 4h49l5 6h39l14 10h18v7H0v96h-18v7h-18l-14 10h-39l-5 6h-49l-5 4h-42l-5 -5h-37Z" fill="'+fill('shell')+'"/>'
  svg+=rect(-235,76,11,146,fill('steel'),2)+rect(-220,79,6,140,'#d97838')+rect(-199,75,6,148,fill('steel'))+rect(-144,77,7,144,fill('steel'))+rect(-43,90,9,118,fill('steel'))+rect(-15,98,14,102,fill('steel'))+grooves(-187,10,4,77,144)+grooves(-82,9,4,87,124)
  svg+='<path d="M-226 103h62l28 12h60l28 10H0v48h-48l-28 10h-60l-28 12h-62Z" fill="#f5fafb"/>'
  svg+='<g fill="'+fill('glass')+'" stroke="#426c82" stroke-width="1.4"><path d="M-213 103Q-233 149 -213 195h8Q-218 149 -205 103Z"/><path d="M-176 104Q-195 149 -176 194Q-151 149 -176 104Z"/><path d="M-134 115Q-124 149 -134 183h20Q-125 149 -114 115Z"/><path d="M-84 115Q-101 149 -84 183Q-71 149 -84 115Z"/><path d="M-31 125Q-49 149 -31 173h7Q-18 149 -24 125Z"/></g>'
  svg+='<path d="M-65 120v20m0 18v20" stroke-width="5"/></g>'
  svg+=line(P-249,T,S,T,'#698496',1,'6 4')
  if(X<L)svg+=rect(X,122,L-X,118,'#cf304633')+line(L,105,L,257,red,2.6,'5 4')
  svg+=line(S,139,S,362,teal,1.6,'4 4')+line(X,99,X,362,first?gold:blue,2,'5 3')
  if(!first&&X>L)svg+=line(L,102,L,270,gold,2,'5 3')
  svg+=arrow(X,S,356,first?gold:blue,fmt(m.ffd))
  svg+=txt(P-134,57,'เลนส์',ink,19)
  if(!first&&X>L+48)svg+=line((X+L)/2,66,(X+L)/2,104,teal,1.6)+txt((X+L)/2-22,56,'อะแดปเตอร์',teal,17)
  svg+='<text transform="translate(533 181) rotate(-90)" text-anchor="middle" font-size="17" fill="'+teal+'">ฟิล์ม / เซนเซอร์</text>'
  return '<div style="padding:10px 0;border-bottom:1px solid #d4e1e5"><b style="color:'+(first?gold:blue)+'">'+(first?'1 · ระยะที่เลนส์ต้องการ':'2 · บอดี้ที่เลือก')+'　'+safe(m.name)+'</b>'+svg+'</svg></div>'
 }
 box.style.cssText='background:#f6f9fa;border:1px solid #d9e4ea;border-radius:12px;padding:12px;color:'+ink+';max-width:660px;margin:14px auto'
 box.innerHTML='<b>ระยะหน้าแปลนถึงระนาบรับภาพ · มม.</b>'+row(true)+row(false)+'<div style="font-weight:700;font-size:1.18em;text-align:center;margin:14px 0;color:'+(d<0?red:teal)+'">'+fmt(a.ffd)+' − '+fmt(b.ffd)+' = '+gap+' มม.</div>'+(d>0?'สีเขียวระหว่างเลนส์กับบอดี้คือช่องว่างตามทฤษฎีสำหรับอะแดปเตอร์':d<0?'สีแดงคือระยะที่ต้องเลื่อนหน้าแปลนเลนส์เข้าไปในบอดี้ แหวนรองธรรมดาชดเชยไม่ได้':'หน้าแปลนอยู่ระนาบเดียวกัน ไม่มีช่องให้เพิ่มความหนา')+'<br><small>ลูกศรใช้สเกลเดียวกันทั้งสองภาพ • รูปทรงบอดี้ ชิ้นเลนส์ และกระจกเป็นภาพประกอบ</small>'
}
function render(){if(!data)return;const a=data.mounts.find(x=>x.id===lens.value),b=data.mounts.find(x=>x.id===body.value);if(!a||!b)return;const d=Number((a.ffd-b.ffd).toFixed(2));gap.textContent=(d>0?'+':'')+d.toFixed(2)+' มม.';example.replaceChildren();flange16($('mount-result'),a,b);if(a.id===b.id){status.textContent='เมาท์เดียวกัน';detail.textContent='ตรวจสอบรุ่นย่อย วงภาพ และการรองรับระบบไฟฟ้าก่อนใช้งาน';}else if(a.id==='efs'&&b.id==='ef'){status.textContent='ไม่ควรใช้โดยตรง';detail.textContent='EF-S อาจชนหรือไม่สามารถติดตั้งบนกล้อง EF ฟูลเฟรมได้';}else if(d>0){status.textContent='มีพื้นที่ทางเรขาคณิต';detail.textContent='อาจใช้อะแดปเตอร์แบบไม่มีกระจกได้ แต่ต้องตรวจสอบอะแดปเตอร์จริง ระยะและขนาดเมาท์ ไม่รับประกันอินฟินิตี้หรือ AF';}else if(d===0){status.textContent='ระยะเท่ากัน ต้องตรวจสอบเฉพาะคู่';detail.textContent='อาจต้องใช้แหวนฝังในเมาท์ เช่น M42 บน Pentax K; ไม่ใช่ทุกคู่ที่ทำได้';}else{status.textContent='อะแดปเตอร์ธรรมดาไม่รักษาระยะเดิม';detail.textContent='อาจเสียอินฟินิตี้หรือต้องใช้ระบบแก้ระยะเฉพาะทาง';}const match=data.examples.find(x=>x.lens===a.id&&x.body===b.id);if(match){example.append(document.createTextNode('ตัวอย่างอะแดปเตอร์ที่มีแหล่งอ้างอิง: '+match.name+' · '));const link=document.createElement('a');link.href=match.source;link.textContent='ตรวจสอบผู้ผลิต';example.append(link);}else example.textContent='ยังไม่มีข้อมูลอะแดปเตอร์รายคู่ในฐานข้อมูลนี้';}lens.addEventListener('change',render);body.addEventListener('change',render);fetch('mounts.json').then(r=>{if(!r.ok)throw Error('HTTP '+r.status);return r.json()}).then(j=>{if(j.schemaVersion!==1||!Array.isArray(j.mounts)||!Array.isArray(j.examples))throw Error('schema');data=j;render()}).catch(()=>{status.textContent='โหลดฐานข้อมูลไม่สำเร็จ';detail.textContent='ใช้ตารางระยะหน้าแปลนด้านล่างแทนได้';});})();