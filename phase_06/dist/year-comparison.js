'use strict';
(()=>{
 const $=id=>document.getElementById(id),canvases=[$('year-2015'),$('year-2026')];
 const view={x:.5,y:.5,z:1};let images=[],drag=null;
 function draw(){
  const m=.5/view.z;view.x=Math.max(m,Math.min(1-m,view.x));view.y=Math.max(m,Math.min(1-m,view.y));
  canvases.forEach((c,i)=>{const r=c.getBoundingClientRect();if(!r.width||!r.height)return;const d=Math.min(window.devicePixelRatio||1,2);c.width=Math.round(r.width*d);c.height=Math.round(r.height*d);const ctx=c.getContext('2d');ctx.clearRect(0,0,c.width,c.height);if(!images[i])return;const im=images[i];ctx.imageSmoothingEnabled=false;ctx.drawImage(im,(view.x-m)*im.width,(view.y-m)*im.height,im.width/view.z,im.height/view.z,0,0,c.width,c.height);});
  $('year-level').value=view.z.toFixed(1)+'×';$('year-out').disabled=view.z===1;$('year-in').disabled=view.z===12;
 }
 function zoom(z){view.z=Math.max(1,Math.min(12,z));draw();}
 $('year-in').onclick=()=>zoom(view.z*1.5);$('year-out').onclick=()=>zoom(view.z/1.5);
 $('year-reset').onclick=()=>{view.x=view.y=.5;$('year-area').value='whole';zoom(1);};
 $('year-area').onchange=e=>{const presets={whole:[.5,.5,1],center:[.5,.5,4],east:[.72,.5,4],south:[.5,.75,4]};[view.x,view.y,view.z]=presets[e.target.value];draw();};
 canvases.forEach(c=>{
  c.addEventListener('pointerdown',e=>{if(e.button!==0)return;c.focus();c.setPointerCapture(e.pointerId);drag={c,id:e.pointerId,x:e.clientX,y:e.clientY};});
  c.addEventListener('pointermove',e=>{if(!drag||drag.c!==c||drag.id!==e.pointerId)return;const r=c.getBoundingClientRect();view.x-=(e.clientX-drag.x)/r.width/view.z;view.y-=(e.clientY-drag.y)/r.height/view.z;drag.x=e.clientX;drag.y=e.clientY;draw();});
  ['pointerup','pointercancel','lostpointercapture'].forEach(n=>c.addEventListener(n,()=>drag=null));
  c.addEventListener('keydown',e=>{if(!['+','=','-','Home','ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();if(e.key==='+'||e.key==='=')zoom(view.z*1.5);else if(e.key==='-')zoom(view.z/1.5);else if(e.key==='Home')$('year-reset').click();else{const step=.06/view.z;view.x+=e.key==='ArrowRight'?step:e.key==='ArrowLeft'?-step:0;view.y+=e.key==='ArrowDown'?step:e.key==='ArrowUp'?-step:0;draw();}});
 });
 new ResizeObserver(draw).observe($('timeline'));window.addEventListener('resize',draw);window.addEventListener('hashchange',()=>requestAnimationFrame(draw));
 Promise.all([2015,2026].map(y=>new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=()=>reject(new Error(String(y)));im.src='year-comparison/'+y+'.png';}))).then(loaded=>{images=loaded;draw();$('year-status').textContent='Both years loaded. Select an area above to start comparing.';}).catch(e=>$('year-status').textContent='Could not load '+e.message+' imagery. Refresh to retry.');
})();
