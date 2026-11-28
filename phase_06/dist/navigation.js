'use strict';
(()=>{
 const inspector=document.getElementById('bengaluru-inspector');
 function route(){
  const hash=location.hash||'#main';
  const timeline=hash==='#timeline';
  const cityComparison=['#main','#compare','#predictions'].includes(hash);
  const explore=hash==='#bengaluru-inspector';
  document.body.classList.toggle('view-timeline',timeline);
  document.body.classList.toggle('view-explore',explore);
  document.body.classList.toggle('view-compare',!explore&&!timeline);
  document.querySelector('header h1').textContent=explore?'Bengaluru, clearly explained.':(window.PROJECT_DATA?.provisionalDemo?'See how your city changes.':'Compare satellite images across years.');
  document.querySelector('header .muted').textContent=explore?'2025 imagery · four linked maps · one area at a time':(window.PROJECT_DATA?.provisionalDemo?'Explore satellite imagery and predicted land-cover change across five benchmark years.':'Choose two years below. These controls change the comparison only.');
  document.querySelectorAll('nav a').forEach(a=>{const selected=timeline?a.hash==='#timeline':explore?a.hash==='#bengaluru-inspector':cityComparison?a.hash==='#compare':a.hash===hash;a.classList.toggle('active',selected);if(selected)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
  requestAnimationFrame(()=>{
   window.dispatchEvent(new Event('resize'));
   if(['#quality','#transitions','#review'].includes(hash))document.querySelector(hash)?.scrollIntoView({block:'start'});
   else window.scrollTo(0,0);
  });
 }
 window.addEventListener('hashchange',route);route();
})();
