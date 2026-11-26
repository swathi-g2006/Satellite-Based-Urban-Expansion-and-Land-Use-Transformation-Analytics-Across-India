'use strict';
(()=>{
 const inspector=document.getElementById('bengaluru-inspector');
 function route(){
  const hash=location.hash||'#main';
  const timeline=['#main','#compare','#timeline'].includes(hash);
  const explore=hash==='#bengaluru-inspector';
  document.body.classList.toggle('view-timeline',timeline);
  document.body.classList.toggle('view-explore',explore);
  document.body.classList.toggle('view-compare',!explore&&!timeline);
  document.querySelector('header h1').textContent=explore?'Bengaluru, clearly explained.':(window.PROJECT_DATA?.provisionalDemo?'Compare predicted cover across years.':'Compare satellite images across years.');
  document.querySelector('header .muted').textContent=explore?'2025 imagery · four linked maps · one area at a time':(window.PROJECT_DATA?.provisionalDemo?'Provisional maps and change estimates; independently measured accuracy is unavailable.':'Choose two years below. These controls change the comparison only.');
  document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',timeline?a.hash==='#compare':explore?a.hash==='#bengaluru-inspector':a.hash===hash));
  if(hash==='#main'||hash==='#compare')window.scrollTo(0,0);
  if(explore)requestAnimationFrame(()=>window.dispatchEvent(new Event('resize')));
 }
 window.addEventListener('hashchange',route);route();
})();
