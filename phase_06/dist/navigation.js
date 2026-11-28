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
  document.querySelector('header h1').textContent=explore?'Bengaluru, clearly explained.':(window.PROJECT_DATA?.provisionalDemo?'Compare Bengaluru, Delhi and Mumbai.':'Compare satellite images across years.');
  document.querySelector('header .muted').textContent=explore?'2025 imagery · four linked maps · one area at a time':(window.PROJECT_DATA?.provisionalDemo?'Choose Bengaluru, Delhi or Mumbai below. Maps and change estimates are provisional; independently measured accuracy is unavailable.':'Choose two years below. These controls change the comparison only.');
  document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',timeline?a.hash==='#timeline':explore?a.hash==='#bengaluru-inspector':cityComparison?a.hash==='#compare':a.hash===hash));
  requestAnimationFrame(()=>{
   window.dispatchEvent(new Event('resize'));
   if(['#quality','#transitions','#review'].includes(hash))document.querySelector(hash)?.scrollIntoView({block:'start'});
   else window.scrollTo(0,0);
  });
 }
 window.addEventListener('hashchange',route);route();
})();
