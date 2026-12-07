(function(){
'use strict';var panel=document.getElementById('o2-tools');if(!panel)return;
function n(id,zero){var el=document.getElementById(id),v=Number(el.value);if(el.value.trim()===''||!Number.isFinite(v)||(zero?v<0:v<=0)||!el.checkValidity())throw Error('กรุณากรอกค่าที่ถูกต้อง');return v;}
function fmt(v){if(!Number.isFinite(v))throw Error('ค่าอยู่นอกช่วงคำนวณ');return v.toLocaleString('th-TH',{maximumFractionDigits:6});}
function seconds(t){if(!Number.isFinite(t)||t<=0)throw Error('เวลาอยู่นอกช่วงคำนวณ');return t<1?'1/'+fmt(1/t)+' วินาที':fmt(t)+' วินาที';}
function run(id,fn){var el=document.getElementById('out-'+id);try{el.textContent=fn();}catch(e){el.textContent=e.message;}}
function update(){
run('crop',function(){return 'เทียบเท่า Full Frame: '+fmt(n('cf')*n('cc'))+' mm';});
run('dof',function(){var f=n('df'),N=n('dn'),s=n('ds')*1000,c=n('dc'),h=f*f/(N*c)+f;if(s<=f)throw Error('ระยะวัตถุต้องมากกว่าระยะโฟกัส');var near=s*(h-f)/(h+s-2*f),far=s>=h?Infinity:s*(h-f)/(h-s);return 'ชัดใกล้: '+fmt(near/1000)+' m\nชัดไกล: '+(far===Infinity?'อนันต์':fmt(far/1000)+' m')+'\nช่วงชัดลึก: '+(far===Infinity?'ถึงอนันต์':fmt((far-near)/1000)+' m');});
run('exp',function(){return 'ชัตเตอร์ใหม่: '+seconds(n('et')*Math.pow(n('en2')/n('en'),2)*n('ei')/n('ei2'));});
run('nd',function(){return 'ชัตเตอร์หลังใส่ ND: '+seconds(n('nt')*Math.pow(2,n('ns',true)));});
run('hyper',function(){var f=n('hf'),h=f*f/(n('hn')*n('hc'))+f;return 'Hyperfocal: '+fmt(h/1000)+' m\nชัดใกล้: '+fmt(h/2000)+' m ถึงอนันต์';});
run('print',function(){var w=n('pw'),h=n('ph'),p=n('pp');return 'ขนาด: '+fmt(w/p)+' × '+fmt(h/p)+' นิ้ว\n'+fmt(w/p*2.54)+' × '+fmt(h/p*2.54)+' cm\n'+fmt(w*h/1000000)+' MP';});
run('time',function(){var count=Math.ceil(n('tv')*n('tf')),t=(count-1)*n('ti');return 'จำนวนภาพ: '+fmt(count)+' ภาพ\nระยะถ่าย: '+fmt(t/60)+' นาที ('+fmt(t)+' วินาที)';});
}
panel.addEventListener('input',update);panel.addEventListener('change',update);update();document.getElementById('o2-tools-status').textContent='พร้อมใช้งาน — เปลี่ยนค่าเพื่อคำนวณทันที';
})();
