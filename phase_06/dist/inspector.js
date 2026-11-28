'use strict';
(async()=>{
 const $=id=>document.getElementById(id),section=$('bengaluru-inspector');
 const names=['Water-like','High vegetation','Mixed vegetation','Dark built / soil mix','Bright built / soil mix'];
 const colors=['#2786dc','#176838','#97cd56','#c16c70','#eac578'];
 const canvases=['satellite','classification','ndvi','probability'].map(n=>$('inspect-'+n));
 const state={zoom:1,x:.5,y:.5,group:0};let images=[],drag=null;
 const explanations={
  vegetation:['Compare the same place in both maps.','The left is a satellite photo. On the right, green shows more vegetation; yellow shows less. These maps describe 2025, not change over time.'],
  classification:['These colours show computer-generated surface groups.','Use the satellite photo on the left to interpret the colours on the right. Similar-looking buildings and soil can belong to the same group. This is not a verified land-use map.'],
  probability:['Choose a surface group below the right-hand map.','Yellow pixels match that group more strongly; purple pixels match it weakly. This is an experimental group match, not the probability that a building or lake is present.'],
  all:['All four maps show the same Bengaluru area in 2025.','Compare the satellite photo and vegetation first. The surface groups and group match are experimental. Drag or zoom any map to move them together.']
 };
 document.querySelectorAll('.layer-picker button').forEach(button=>button.addEventListener('click',()=>{
  section.dataset.layer=button.dataset.layer;
  document.querySelectorAll('.layer-picker button').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  const box=$('layer-explanation');const title=document.createElement('strong'),description=document.createElement('span');
  [title.textContent,description.textContent]=explanations[button.dataset.layer];box.replaceChildren(title,description);requestAnimationFrame(draw);
 }));
 names.forEach((n,i)=>{ $('inspect-class').add(new Option(n,i));const item=document.createElement('span'),swatch=document.createElement('i');swatch.className='swatch';swatch.style.background=colors[i];item.append(swatch,document.createTextNode(n));$('inspect-legend').append(item);});
 function clamp(){const margin=.5/state.zoom;state.x=Math.max(margin,Math.min(1-margin,state.x));state.y=Math.max(margin,Math.min(1-margin,state.y));}
 function draw(){
  clamp();canvases.forEach((c,i)=>{const r=c.getBoundingClientRect();if(!r.width||!r.height)return;const d=Math.min(devicePixelRatio||1,2);c.width=Math.round(r.width*d);c.height=Math.round(r.height*d);const ctx=c.getContext('2d');ctx.fillStyle='#202a36';ctx.fillRect(0,0,c.width,c.height);const img=images[i===3?3+state.group:i];if(!img)return;ctx.imageSmoothingEnabled=false;ctx.drawImage(img,(state.x-.5/state.zoom)*img.width,(state.y-.5/state.zoom)*img.height,img.width/state.zoom,img.height/state.zoom,0,0,c.width,c.height);});
  $('inspect-level').value=state.zoom.toFixed(1)+'×';$('inspect-zoom').value=state.zoom;$('inspect-out').disabled=state.zoom<=1;$('inspect-in').disabled=state.zoom>=12;
 }
 function zoom(value,px=.5,py=.5){const old=state.zoom;state.zoom=Math.max(1,Math.min(12,value));state.x+=(px-.5)*(1/old-1/state.zoom);state.y+=(py-.5)*(1/old-1/state.zoom);draw();}
 canvases.forEach(c=>{
  c.addEventListener('wheel',e=>{if(!e.ctrlKey)return;e.preventDefault();const r=c.getBoundingClientRect();zoom(state.zoom*Math.exp(-e.deltaY*.002),(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height);},{passive:false});
  c.addEventListener('pointerdown',e=>{if(e.button!==0)return;c.focus();c.setPointerCapture(e.pointerId);drag={id:e.pointerId,c,x:e.clientX,y:e.clientY};});
  c.addEventListener('pointermove',e=>{if(!drag||drag.c!==c||drag.id!==e.pointerId)return;const r=c.getBoundingClientRect();state.x-=(e.clientX-drag.x)/r.width/state.zoom;state.y-=(e.clientY-drag.y)/r.height/state.zoom;drag.x=e.clientX;drag.y=e.clientY;draw();});
  ['pointerup','pointercancel','lostpointercapture'].forEach(type=>c.addEventListener(type,()=>{drag=null;}));
  c.addEventListener('keydown',e=>{if(['+','=','-','ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home'].includes(e.key)){e.preventDefault();if(e.key==='+'||e.key==='=')zoom(state.zoom*1.3);else if(e.key==='-')zoom(state.zoom/1.3);else if(e.key==='Home'){state.zoom=1;state.x=state.y=.5;draw();}else{const step=.08/state.zoom;state.x+=e.key==='ArrowRight'?step:e.key==='ArrowLeft'?-step:0;state.y+=e.key==='ArrowDown'?step:e.key==='ArrowUp'?-step:0;draw();}}});
 });
 $('inspect-in').onclick=()=>zoom(state.zoom*1.4);$('inspect-out').onclick=()=>zoom(state.zoom/1.4);$('inspect-zoom').oninput=e=>zoom(Number(e.target.value));$('inspect-reset').onclick=()=>{state.x=state.y=.5;zoom(1);};$('inspect-class').onchange=e=>{state.group=Number(e.target.value);draw();};
 function syncExpanded(){
  const expanded=!!document.fullscreenElement||section.classList.contains('inspect-expanded');
  $('inspect-expand').textContent=expanded?'Exit expanded view':'Expand view';
  $('inspect-expand').setAttribute('aria-expanded',String(expanded));
  document.body.classList.toggle('inspect-open',section.classList.contains('inspect-expanded'));
  draw();
 }
 $('inspect-expand').setAttribute('aria-expanded','false');
 $('inspect-expand').onclick=async()=>{
  if(section.classList.contains('inspect-expanded'))section.classList.remove('inspect-expanded');
  else if(document.fullscreenElement)await document.exitFullscreen();
  else if(window.matchMedia('(max-width:950px)').matches||!section.requestFullscreen)section.classList.add('inspect-expanded');
  else try{await section.requestFullscreen();}catch{section.classList.add('inspect-expanded');}
  syncExpanded();
 };
 document.addEventListener('fullscreenchange',syncExpanded);
 document.addEventListener('keydown',e=>{if(e.key==='Escape'){section.classList.remove('inspect-expanded');syncExpanded();}});
 window.addEventListener('hashchange',()=>{section.classList.remove('inspect-expanded');syncExpanded();});
 new ResizeObserver(draw).observe(section);
 window.addEventListener('resize',draw);
 try{images=await Promise.all(['satellite','classification','ndvi',...names.map((_,i)=>'probability-'+i)].map(n=>new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=()=>reject(new Error(n));im.src='bengaluru/'+n+'.png';})));draw();$('inspect-status').textContent='2025 maps ready · both views move together';}
 catch(e){$('inspect-status').textContent='Map layer failed to load: '+e.message+'. Refresh to retry.';}
})();
