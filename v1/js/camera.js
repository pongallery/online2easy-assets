(function(){'use strict';
window.Online2EasyModules=window.Online2EasyModules||{};
window.Online2EasyModules.camera=async function(base){
var body=document.getElementById('o2-db-rows');
var status=document.getElementById('o2-db-status');
var note=document.getElementById('o2-db-source');
try{
var response=await fetch(new URL('data/cameras.json',base),{credentials:'omit'});
if(!response.ok)throw Error('HTTP '+response.status);
var payload=await response.json();
if(payload.schemaVersion!==1||!Array.isArray(payload.cameras)||!payload.cameras.length)throw Error('Invalid data');
var list=payload.cameras;
var frag=document.createDocumentFragment();
list.forEach(function(c){
if(!['brand','model','type','sensor','mount'].every(function(k){return typeof c[k]==='string'&&c[k].trim();})||!Number.isInteger(c.year)||!Number.isFinite(c.mp))throw Error('Invalid camera');
var tr=document.createElement('tr');['brand','year','type','sensor','mp'].forEach(function(k){tr.dataset[k]=c[k];});tr.dataset.name=c.brand+' '+c.model;
['brand','model','year','type','sensor','mp','mount'].forEach(function(k){var td=document.createElement('td');td.textContent=c[k];tr.appendChild(td);});
var td=document.createElement('td'),a=document.createElement('a');a.href='/search?q='+encodeURIComponent(tr.dataset.name);a.textContent='ค้นหาบทความ';a.setAttribute('aria-label','ค้นหาบทความ '+tr.dataset.name);td.appendChild(a);tr.appendChild(td);frag.appendChild(tr);
});
['brand','sensor','type','year'].forEach(function(k){var el=document.getElementById('o2-db-'+k),values=Array.from(new Set(list.map(function(c){return String(c[k]);}))).sort(function(a,b){return k==='year'?Number(b)-Number(a):a.localeCompare(b);});el.replaceChildren(new Option('ทั้งหมด',''));values.forEach(function(v){el.add(new Option(v,v));});});
body.replaceChildren(frag);note.textContent='ข้อมูลจาก GitHub · '+list.length+' รุ่น';
}catch(e){note.textContent='โหลดฐานข้อมูล GitHub ไม่สำเร็จ — ใช้ข้อมูลสำรอง 12 รุ่น';}
(function(){'use strict';var el=function(id){return document.getElementById(id);};var body=el('o2-db-rows');if(!body)return;var rows=Array.from(body.rows),keys=['brand','sensor','type','year'];function render(){var q=el('o2-db-q').value.trim().toLowerCase(),sort=el('o2-db-sort').value,count=0;rows.sort(function(a,b){if(sort==='new')return Number(b.dataset.year)-Number(a.dataset.year);if(sort==='old')return Number(a.dataset.year)-Number(b.dataset.year);if(sort==='mp')return Number(b.dataset.mp)-Number(a.dataset.mp);return a.dataset.name.localeCompare(b.dataset.name);});rows.forEach(function(r){var ok=keys.every(function(k){var v=el('o2-db-'+k).value;return !v||r.dataset[k]===v;})&&r.textContent.toLowerCase().includes(q);r.hidden=!ok;if(ok)count++;body.appendChild(r);});el('o2-db-status').textContent=count?'พบ '+count+' จาก '+rows.length+' รุ่น':'ไม่พบกล้องที่ตรงกับเงื่อนไข';}['q','brand','sensor','type','year','sort'].forEach(function(k){el('o2-db-'+k).addEventListener(k==='q'?'input':'change',render);});el('o2-db-reset').addEventListener('click',function(){['q'].concat(keys).forEach(function(k){el('o2-db-'+k).value='';});el('o2-db-sort').value='name';render();});render();})();

};})();
