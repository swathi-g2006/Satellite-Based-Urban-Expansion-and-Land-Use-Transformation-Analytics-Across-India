'use strict';
(() => {
 const D=window.PROJECT_DATA;
 const $=id=>document.getElementById(id);
 if(!D){$('notice').textContent='Project data is unavailable. Run the dashboard data builder.';return;}
 function loadPreview(id,epoch){const img=$(id);const previewPath=$('map-layer')?.value==='classification'?epoch.classificationPreview:epoch.preview;const url=previewPath+'?snapshot='+encodeURIComponent(D.asOf)+'&source='+encodeURIComponent(epoch.status);img.dataset.previewUrl=url;img.dataset.retries='0';img.src=url;}
 ['before-image','after-image'].forEach(id=>{const img=$(id);img.addEventListener('error',()=>{const n=Number(img.dataset.retries||0);if(n<2){img.dataset.retries=String(n+1);const requested=img.dataset.previewUrl;setTimeout(()=>{if(img.dataset.previewUrl===requested)img.src=requested+'&retry='+Date.now();},800);}else{$('map-empty').textContent='The imagery preview could not load. Refresh the page to retry.';$('map-empty').hidden=false;}});img.addEventListener('load',()=>{if($('city').value==='Bengaluru'&&$('before-image').naturalWidth>0&&$('after-image').naturalWidth>0)$('map-empty').hidden=true;});});
 const colours=['#cb785d','#cba940','#43866a','#87ad63','#568fae','#b6a48b'];
 const label=s=>s.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());
 const number=n=>Number.isFinite(n)?n.toLocaleString('en-IN',{maximumFractionDigits:2}):'Unavailable';
 const text=(tag,value,cls)=>{const e=document.createElement(tag);e.textContent=value;if(cls)e.className=cls;return e;};
 let result=null;
 function download(name,body,type){const url=URL.createObjectURL(new Blob([body],{type}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
 function option(select,value,title){const o=new Option(title,value);select.add(o);}
 D.cities.forEach(c=>option($('city'),c,c));
 [2010,2015,2020,2025,2026].forEach(y=>{option($('before'),y,y);option($('after'),y,y);});
 $('before').options[4].disabled=true;$('after').options[0].disabled=true;
 $('before').value='2015';$('after').value='2026';
 if($('map-layer')){const have=D.epochs.some(e=>e.classificationPreview);$('map-layer').value=have?'classification':'imagery';$('map-layer').options[0].disabled=!have;}
 $('preview-note').textContent=D.previewNote;$('aoi-note').textContent=D.aoiNote;
 $('as-of').textContent='Evidence snapshot · '+D.asOf;
 D.classes.forEach((c,i)=>{const item=text('span','');const swatch=text('i','', 'swatch');swatch.style.background=colours[i];item.append(swatch,document.createTextNode(label(c.id)));$('legend').append(item);});
 function key(){return ['urban-review-v1',$('city').value,$('before').value,$('after').value].join(':');}
 function loadNote(){let note={};try{note=JSON.parse(localStorage.getItem(key())||'{}');}catch{}$('notes').value=note.note||'';$('check-source').checked=!!note.sourceInspected;$('check-quality').checked=!!note.qualityInspected;$('note-status').textContent='';}
 function note(){return {city:$('city').value,before:Number($('before').value),after:Number($('after').value),note:$('notes').value,sourceInspected:$('check-source').checked,qualityInspected:$('check-quality').checked,evidenceSnapshot:D.asOf,analyticalApproval:false};}
 function sourceCard(id,epoch,year){const card=$(id);card.replaceChildren();card.append(text('h3',String(year)));
  if(!epoch){card.append(text('p','No processed imagery is available for this selection.'));return;}
  if(epoch.classificationDownload){const link=text('a','Download provisional class GeoTIFF');link.href=epoch.classificationDownload;link.download='';card.append(link);}
  card.append(text('p',epoch.source));const bar=text('div','', 'coverage');const fill=text('span','');fill.style.width=Math.min(100,Math.max(0,epoch.coverage||0))+'%';if(epoch.coverage<90)fill.className='low';bar.append(fill);bar.setAttribute('role','progressbar');bar.setAttribute('aria-label',year+' valid imagery coverage');bar.setAttribute('aria-valuemin','0');bar.setAttribute('aria-valuemax','100');bar.setAttribute('aria-valuenow',Number.isFinite(epoch.coverage)?epoch.coverage.toFixed(2):'0');card.append(bar,text('p',number(epoch.coverage)+'% valid imagery · '+(epoch.observations??'—')+' dates'),text('span',epoch.approved?'Imagery accepted':'Candidate imagery · acceptance unresolved','status-label'));
 }
 function swipe(){const value=$('swipe').value;$('after-image').style.clipPath=`inset(0 0 0 ${value}%)`;$('divider').style.left=value+'%';}
 function scale(){const map=$('map');const width=Math.min(map.clientWidth,map.clientHeight*2194/2237);document.querySelector('.scale span').style.width=(width*10000/D.previewGrid.widthMeters)+'px';}
 function renderMatrix(summary){const content=$('transition-content');content.className='table-wrap';content.replaceChildren();const table=document.createElement('table');table.append(text('caption','Class transitions over the common valid footprint (km²)'));const head=document.createElement('tr');head.append(text('th','From / To'));D.classes.forEach(c=>head.append(text('th',label(c.id))));const thead=document.createElement('thead');thead.append(head);table.append(thead);const body=document.createElement('tbody');summary.transition_matrix_km2.forEach((row,i)=>{const tr=document.createElement('tr');tr.append(text('th',label(D.classes[i].id)));row.forEach(v=>tr.append(text('td',number(v))));body.append(tr);});table.append(body);content.append(table);}
 function render(event){const city=$('city').value;let before=Number($('before').value),after=Number($('after').value);
  if(before>=after){const years=[2010,2015,2020,2025,2026];if(event?.target?.id==='after'){before=years.filter(y=>y<after).pop();$('before').value=String(before);}else{after=years.find(y=>y>before);$('after').value=String(after);}}
  const ready=city==='Bengaluru';const a=ready?D.epochs.find(e=>e.year===before):null;const b=ready?D.epochs.find(e=>e.year===after):null;
  result=ready?D.results.find(r=>r.pair===`${before}_${after}`):null;
  $('map-title').textContent=ready?city+' study envelope':city+' - awaiting data';$('aoi-note').textContent=ready?D.aoiNote:'No verified study boundary is loaded for this city.';$('before-tag').textContent=before;$('after-tag').textContent=after;
  const classLayer=$('map-layer')?.value==='classification';const hasImages=!!(a&&b&&(!classLayer||(a.classificationPreview&&b.classificationPreview)));document.querySelectorAll('.map-tag,.north,.scale').forEach(e=>e.hidden=!hasImages);$('preview-note').textContent=hasImages?(classLayer?'Provisional predicted land cover. Classes come from a 2020 proxy-trained model transferred to each year. Grey is unavailable; these are not independently verified labels.':D.previewNote):'No imagery preview is available for this selection.';$('before-image').hidden=!hasImages;$('after-image').hidden=!hasImages;$('divider').hidden=!hasImages;$('swipe').disabled=!hasImages;
  if(hasImages){loadPreview('before-image',a);loadPreview('after-image',b);$('before-image').alt=`${city}, ${before}, ${a.source}, ${classLayer?'provisional class predictions':'surface-reflectance preview'}`;$('after-image').alt=`${city}, ${after}, ${b.source}, ${classLayer?'provisional class predictions':'surface-reflectance preview'}`;}
  $('map-empty').hidden=hasImages;if(!hasImages)$('map-empty').textContent=ready?'One or both imagery epochs are unavailable.':city+' is in the project scope. Processed imagery and analytical outputs are not available in this snapshot.';
  $('notice').textContent=result?(result.provisional?'PROVISIONAL DEMONSTRATION: predicted changes from a proxy-trained 2020 model. These are not independently validated planning or publication results.':'Approved comparison selected. Review its quality and source record before export.'):ready?'Imagery can be inspected. Urban-growth metrics remain unavailable until the classification pair and analytical release are approved.':city+' has no processed results in this snapshot. Select Bengaluru to inspect available pilot imagery.';
  sourceCard('source-before',a,before);sourceCard('source-after',b,after);
  $('common-note').textContent=classLayer?'Valid predicted pixels; not measured accuracy':'Imagery support, not model accuracy';const pair=ready?(classLayer?D.classificationPairs?.[`${before}_${after}`]:D.pairs[`${before}_${after}`]):null;$('common').textContent=pair&&Number.isFinite(pair.commonValidPixelsPct)?number(pair.commonValidPixelsPct)+'%':'Unavailable';
  $('quality-note').textContent=!hasImages?'No source comparison is available.':a.source!==b.source?'Different sensors: imagery appearance and indices are not proof of land-cover change. Cross-sensor acceptance must be resolved before scientific use; current predictions are provisional.':'Same source family. Seasonal, atmospheric and classification quality still require review.';
  $('dates').replaceChildren();[a,b].filter(Boolean).forEach(e=>$('dates').append(text('p',e.year+': '+e.dates.join(', '))));
  for(const [id,field] of [['gain','built_up_gain_km2'],['loss','built_up_loss_km2'],['net','built_up_net_change_km2']])$(id).textContent=result?number(result.summary[field])+' km²':'Unavailable';
  $('export-analysis').disabled=!result;
  if(result){renderMatrix(result.summary);if(result.provisional)$('transition-content').prepend(text('p','Provisional predicted transitions - uncorrected mapped areas; classification error and temporal-transfer uncertainty are not quantified.','quality-note'));}else{$('transition-content').className='empty-state';$('transition-content').replaceChildren(text('b','Approved transitions are not available yet.'),text('p','Classification maps and their independent quality review are required before gain, loss or class transitions can be shown.'));}
  renderModel(ready);loadNote();swipe();scale();
 }
 ['city','before','after','map-layer'].forEach(id=>$(id).addEventListener('change',render));$('swipe').addEventListener('input',swipe);window.addEventListener('resize',scale);
 $('save-note').addEventListener('click',()=>{try{localStorage.setItem(key(),JSON.stringify(note()));$('note-status').textContent='Saved in this browser.';}catch{$('note-status').textContent='Browser storage unavailable. Download the note instead.';}});
 $('download-note').addEventListener('click',()=>download('review-note.json',JSON.stringify(note(),null,2),'application/json'));
 $('export-status').addEventListener('click',()=>download('urban-observatory-status.json',JSON.stringify(D,null,2),'application/json'));
 $('export-analysis').addEventListener('click',()=>{if(!result)return;const rows=[['initial_class/final_class',...D.classes.map(c=>c.id)],...result.summary.transition_matrix_km2.map((r,i)=>[D.classes[i].id,...r])];if(result.provisional)rows.unshift(['result_status','provisional_demo'],['warning','Proxy-map-trained predictions; not independently verified change or error-adjusted area']);download((result.provisional?'provisional-':'')+'transition-matrix-'+result.pair+'.csv',rows.map(r=>r.join(',')).join('\r\n'),'text/csv');});

 function renderModel(ready){const panel=$('model-evaluation');if(!panel)return;panel.hidden=!ready||!D.demoModel;if(panel.hidden)return;const m=D.demoModel;$('model-summary').textContent='Training: '+number(m.training_sample_count)+' proxy samples from '+m.training_epoch+'. Held-out samples: '+number(m.heldout_sample_count)+'. Sample agreement: '+number(m.sample_proxy_agreement*100)+'%; stratum-weighted proxy agreement: '+number(m.stratum_weighted_holdout_proxy_agreement*100)+'%.';const table=document.createElement('table');const head=document.createElement('tr');['Class','Proxy precision','Proxy recall','Sample support'].forEach(v=>head.append(text('th',v)));table.append(head);D.classes.forEach(c=>{const q=m.per_class_proxy_agreement[String(c.code)];if(!q)return;const row=document.createElement('tr');[label(c.id),number(q.precision*100)+'%',number(q.recall*100)+'%',number(q.support)].forEach(v=>row.append(text('td',v)));table.append(row);});$('model-class-metrics').replaceChildren(table);}
 if($('export-model'))$('export-model').addEventListener('click',()=>download('provisional-model-proxy-evaluation.json',JSON.stringify(D.demoModel,null,2),'application/json'));

 document.querySelectorAll('nav a').forEach(a=>a.addEventListener('click',()=>{document.querySelectorAll('nav a').forEach(x=>x.classList.remove('active'));a.classList.add('active');}));
 render();
})();
