'use strict';
(() => {
 const D=window.PROJECT_DATA;
 const $=id=>document.getElementById(id);
 if(!D){$('notice').hidden=false;$('notice').textContent='Project data is unavailable. Run the dashboard data builder.';return;}
 function loadPreview(id,epoch){const img=$(id);const previewPath=$('map-layer')?.value==='classification'?epoch.classificationPreview:epoch.preview;const url=previewPath+'?snapshot='+encodeURIComponent(D.asOf)+'&source='+encodeURIComponent(epoch.status);img.dataset.previewUrl=url;img.dataset.retries='0';img.src=url;}
 ['before-image','after-image'].forEach(id=>{const img=$(id);img.addEventListener('error',()=>{const n=Number(img.dataset.retries||0);if(n<2){img.dataset.retries=String(n+1);const requested=img.dataset.previewUrl;setTimeout(()=>{if(img.dataset.previewUrl===requested)img.src=requested+'&retry='+Date.now();},800);}else{$('map-empty').textContent='The imagery preview could not load. Refresh the page to retry.';$('map-empty').hidden=false;}});img.addEventListener('load',()=>{if(active()&&$('before-image').naturalWidth>0&&$('after-image').naturalWidth>0)$('map-empty').hidden=true;});});
 const colours=['#cb785d','#cba940','#43866a','#87ad63','#568fae','#b6a48b'];
 const label=s=>s.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());
 const active=()=>D.cityData?.[$('city').value]||($('city').value==='Bengaluru'?D:null);
 const number=n=>Number.isFinite(n)?n.toLocaleString('en-IN',{maximumFractionDigits:2}):'Unavailable';
 const text=(tag,value,cls)=>{const e=document.createElement(tag);e.textContent=value;if(cls)e.className=cls;return e;};
 let result=null;
 function download(name,body,type){const url=URL.createObjectURL(new Blob([body],{type}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
 function option(select,value,title){const o=new Option(title,value);select.add(o);}
 D.cities.forEach(c=>option($('city'),c,c));
 [2010,2015,2020,2025,2026].forEach(y=>{option($('before'),y,y);option($('after'),y,y);});
 $('before').options[4].disabled=true;$('after').options[0].disabled=true;
 $('before').value='2010';$('after').value='2026';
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
  if(epoch.rapidSubset)card.append(text('p','Rapid verified scene subset; full-season acceptance is not established.','quality-note'));
  if(Number.isFinite(epoch.hazeFraction))card.append(text('p',number(epoch.hazeFraction*100)+'% of valid pixels include retained haze or moderate aerosol.','quality-note'));
  card.append(text('p',epoch.source));const bar=text('div','', 'coverage');const fill=text('span','');fill.style.width=Math.min(100,Math.max(0,epoch.coverage||0))+'%';if(epoch.coverage<90)fill.className='low';bar.append(fill);bar.setAttribute('role','progressbar');bar.setAttribute('aria-label',year+' valid imagery coverage');bar.setAttribute('aria-valuemin','0');bar.setAttribute('aria-valuemax','100');bar.setAttribute('aria-valuenow',Number.isFinite(epoch.coverage)?epoch.coverage.toFixed(2):'0');card.append(bar,text('p',number(epoch.coverage)+'% valid imagery · '+(epoch.observations??'—')+' dates'),text('span',epoch.approved?'Imagery accepted':'Candidate imagery · acceptance unresolved','status-label'));
 }
 function swipe(){const value=$('swipe').value;$('after-image').style.clipPath=`inset(0 0 0 ${value}%)`;$('divider').style.left=value+'%';}
 function scale(){const map=$('map');const grid=active()?.previewGrid||D.previewGrid;const width=Math.min(map.clientWidth,map.clientHeight*grid.widthMeters/(grid.heightMeters||67110));document.querySelector('.scale span').style.width=(width*10000/grid.widthMeters)+'px';}
 function renderMatrix(summary){const content=$('transition-content');content.className='table-wrap';content.replaceChildren();const table=document.createElement('table');table.append(text('caption','Class transitions over the common valid footprint (km²)'));const head=document.createElement('tr');head.append(text('th','From / To'));D.classes.forEach(c=>head.append(text('th',label(c.id))));const thead=document.createElement('thead');thead.append(head);table.append(thead);const body=document.createElement('tbody');summary.transition_matrix_km2.forEach((row,i)=>{const tr=document.createElement('tr');tr.append(text('th',label(D.classes[i].id)));row.forEach(v=>tr.append(text('td',number(v))));body.append(tr);});table.append(body);content.append(table);}
 function render(event){const city=$('city').value;let before=Number($('before').value),after=Number($('after').value);
  if(before>=after){const years=[2010,2015,2020,2025,2026];if(event?.target?.id==='after'){before=years.filter(y=>y<after).pop();$('before').value=String(before);}else{after=years.find(y=>y>before);$('after').value=String(after);}}
  if($('comparison-context'))$('comparison-context').textContent=city+' / '+before+' to '+after;
  const dataset=active();const ready=!!dataset;if($('observation-window'))$('observation-window').textContent=city==='Bengaluru'?'January – March':'January – May';const a=ready?dataset.epochs.find(e=>e.year===before):null;const b=ready?dataset.epochs.find(e=>e.year===after):null;
  result=ready?dataset.results.find(r=>r.pair===`${before}_${after}`):null;
  $('map-title').textContent=ready?city+' study envelope':city+' - awaiting data';$('aoi-note').textContent=ready?dataset.aoiNote:'No verified study boundary is loaded for this city.';$('before-tag').textContent=before;$('after-tag').textContent=after;
  const classLayer=$('map-layer')?.value==='classification';document.querySelector('.map-legend').hidden=!classLayer;const hasImages=!!(a&&b&&(!classLayer||(a.classificationPreview&&b.classificationPreview)));document.querySelectorAll('.map-tag,.north,.scale').forEach(e=>e.hidden=!hasImages);$('preview-note').textContent=hasImages?(classLayer?'Provisional predicted land cover. Classes come from a 2020 proxy-trained model transferred to each year. Grey is unavailable; these are not independently verified labels.':dataset.previewNote):'No imagery preview is available for this selection.';$('before-image').hidden=!hasImages;$('after-image').hidden=!hasImages;$('divider').hidden=!hasImages;$('swipe').disabled=!hasImages;
  if(hasImages){loadPreview('before-image',a);loadPreview('after-image',b);$('before-image').alt=`${city}, ${before}, ${a.source}, ${classLayer?'provisional class predictions':'surface-reflectance preview'}`;$('after-image').alt=`${city}, ${after}, ${b.source}, ${classLayer?'provisional class predictions':'surface-reflectance preview'}`;}
  $('map-empty').hidden=hasImages;if(!hasImages)$('map-empty').textContent=ready?'One or both imagery epochs are unavailable.':city+' is in the project scope. Processed imagery and analytical outputs are not available in this snapshot.';
  $('notice').hidden=!!result;
  $('notice').textContent=result?'':ready?'No analysis has been generated for this year pair.':city+' has no processed results in this snapshot.';
  sourceCard('source-before',a,before);sourceCard('source-after',b,after);
  $('common-note').textContent=classLayer?'Valid predicted pixels; not measured accuracy':'Imagery support, not model accuracy';const pair=ready?(classLayer?dataset.classificationPairs?.[`${before}_${after}`]:dataset.pairs[`${before}_${after}`]):null;$('common').textContent=pair&&Number.isFinite(pair.commonValidPixelsPct)?number(pair.commonValidPixelsPct)+'%':'Unavailable';
  $('quality-note').textContent=!hasImages?'No source comparison is available.':a.source!==b.source?'Different sensors: imagery appearance and indices are not proof of land-cover change. Cross-sensor acceptance must be resolved before scientific use; current predictions are provisional.':'Same source family. Seasonal, atmospheric and classification quality still require review.';
  $('dates').replaceChildren();[a,b].filter(Boolean).forEach(e=>$('dates').append(text('p',e.year+': '+e.dates.join(', '))));
  for(const [id,field] of [['gain','built_up_gain_km2'],['loss','built_up_loss_km2'],['net','built_up_net_change_km2']])$(id).textContent=result?number(result.summary[field])+' km²':'Unavailable';
  $('export-analysis').disabled=!result;
  if(result){renderMatrix(result.summary);if(result.provisional)$('transition-content').prepend(text('p','Provisional predicted transitions - uncorrected mapped areas; classification error and temporal-transfer uncertainty are not quantified.','quality-note'));}else{$('transition-content').className='empty-state';$('transition-content').replaceChildren(text('b','No generated analysis for this year pair.'),text('p','All benchmark year pairs have provisional results. Reload the dashboard if this comparison is missing.'));}
  if(dataset?.seasonNote)$('quality-note').textContent+=' '+dataset.seasonNote;
  if(result?.provisional)$('quality-note').textContent+=' Predictions use a proxy-trained 2020 model and are not independently validated. Negative net predictions may reflect classification, haze or sensor errors and do not establish physical urban decline.';
  if(result?.summary.pair_coverage_gate_pass===false)$('quality-note').textContent+=' Coverage gate failed: '+number(result.summary.pair_coverage_pct)+'% common valid area, below 90%. Estimates cover only the valid subset; gaps remain masked.';
  renderModel(ready,dataset);loadNote();swipe();scale();
 }
 ['city','before','after','map-layer'].forEach(id=>$(id).addEventListener('change',render));$('swipe').addEventListener('input',swipe);window.addEventListener('resize',scale);
 $('save-note').addEventListener('click',()=>{try{localStorage.setItem(key(),JSON.stringify(note()));$('note-status').textContent='Saved in this browser.';}catch{$('note-status').textContent='Browser storage unavailable. Download the note instead.';}});
 $('header-report').addEventListener('click',()=>$('download-note').click());
 $('download-note').addEventListener('click',async()=>{
  const n=note(),button=$('download-note');
  const dataset=active();n.report={epochs:[n.before,n.after].map(year=>dataset?.epochs.find(e=>e.year===year)),model:dataset?.demoModel,result:result?.summary,classes:D.classes,aoiNote:dataset?.aoiNote,seasonNote:dataset?.seasonNote};button.disabled=true;const headerButton=$('header-report'),headerLabel=headerButton.innerHTML;headerButton.disabled=true;headerButton.textContent='Preparing PDF...';
  try{const filename=n.city.toLowerCase()+'-assessment-report-'+n.before+'-'+n.after+'.pdf';const pdf=await window.createReviewNotePdf(n);download(filename,pdf,'application/pdf');$('note-status').textContent='Assessment PDF downloaded: '+filename;}
  catch{$('note-status').textContent='PDF could not be generated. Check that both maps load, then try again.';}
  finally{button.disabled=false;headerButton.disabled=false;headerButton.innerHTML=headerLabel;}
 });
 function projectStatusReport(){
  const lines=['INDIA URBAN OBSERVATORY - PROJECT STATUS','Evidence snapshot: '+D.asOf,'','Status: Working provisional demonstration','Independent ground-truth validation: Not established','Scientific release: Not approved',''];
  let maps=0,comparisons=0;
  for(const city of D.cities){
   const dataset=city==='Bengaluru'?D:D.cityData?.[city];if(!dataset)continue;
   maps+=dataset.epochs.length;comparisons+=dataset.results.length;
   lines.push(city.toUpperCase(),dataset.epochs.length+' classified maps; '+dataset.results.length+' change comparisons','Valid classified coverage by year:');
   dataset.epochs.forEach(e=>lines.push('  '+e.year+': '+number(e.coverage)+'%'));
   const failed=dataset.results.filter(r=>r.summary.pair_coverage_gate_pass===false).length;
   lines.push('Comparisons below the 90% common-coverage threshold: '+failed,'');
  }
  lines.splice(7,0,'Total: '+maps+' classified maps and '+comparisons+' change comparisons','');
  lines.push('CURRENT SELECTION',$('city').value+': '+$('before').value+' to '+$('after').value);
  if(result){const q=result.summary;lines.push('Predicted built-up gain: '+number(q.built_up_gain_km2)+' km2','Predicted built-up loss: '+number(q.built_up_loss_km2)+' km2','Predicted net change: '+number(q.built_up_net_change_km2)+' km2','Common valid coverage: '+number(q.pair_coverage_pct)+'%','90% coverage threshold: '+(q.pair_coverage_gate_pass?'Passed':'FAILED - estimates cover the valid subset only'));}
  else lines.push('Change analysis unavailable for this selection.');
  lines.push('','LIMITATIONS','All changes are provisional model-map differences, not independently verified urban growth.','Models use public proxy land-cover labels; agreement with these labels is not independent accuracy.','Missing imagery stays masked. Low-coverage comparisons remain flagged.','Sensor, haze, season and classification errors can affect predicted gains and losses.','Bengaluru uses January-March; Delhi and Mumbai use January-May.','Use Export analysis CSV for the selected transition matrix.');
  return lines.join('\r\n')+'\r\n';
 }
 $('export-status').addEventListener('click',()=>download('urban-observatory-project-status.txt',projectStatusReport(),'text/plain;charset=utf-8'));
 $('export-analysis').addEventListener('click',()=>{if(!result)return;const rows=[['initial_class/final_class',...D.classes.map(c=>c.id)],...result.summary.transition_matrix_km2.map((r,i)=>[D.classes[i].id,...r])];rows.unshift(['city',$('city').value],['common_coverage_pct',result.summary.pair_coverage_pct],['coverage_gate_pass',result.summary.pair_coverage_gate_pass]);if(result.provisional)rows.unshift(['result_status','provisional_demo'],['warning','Proxy-map-trained predictions; not independently verified change or error-adjusted area']);download((result.provisional?'provisional-':'')+$('city').value.toLowerCase()+'-transition-matrix-'+result.pair+'.csv',rows.map(r=>r.join(',')).join('\r\n'),'text/csv');});

 function renderModel(ready,dataset){const panel=$('model-evaluation');if(!panel)return;panel.hidden=!ready||!dataset?.demoModel;if(panel.hidden)return;panel.querySelector('.eyebrow').textContent=$('city').value.toUpperCase()+' DEMONSTRATION MODEL';const m=dataset.demoModel;$('model-summary').textContent='Training: '+number(m.training_sample_count)+' proxy samples from '+m.training_epoch+'. Held-out samples: '+number(m.heldout_sample_count)+'. Sample agreement: '+number(m.sample_proxy_agreement*100)+'%; stratum-weighted proxy agreement: '+number(m.stratum_weighted_holdout_proxy_agreement*100)+'%.';const table=document.createElement('table');const head=document.createElement('tr');['Class','Proxy precision','Proxy recall','Sample support'].forEach(v=>head.append(text('th',v)));table.append(head);D.classes.forEach(c=>{const q=m.per_class_proxy_agreement[String(c.code)];if(!q)return;const row=document.createElement('tr');[label(c.id),number(q.precision*100)+'%',number(q.recall*100)+'%',number(q.support)].forEach(v=>row.append(text('td',v)));table.append(row);});$('model-class-metrics').replaceChildren(table);}
 function modelEvaluationReport(){
  const m=active()?.demoModel;if(!m)return null;
  const pct=v=>Number.isFinite(v)?number(v*100)+'%':'Not available';
  const lines=['INDIA URBAN OBSERVATORY - MODEL EVALUATION',$('city').value+' - provisional demonstration','Evidence snapshot: '+D.asOf,'','MODEL SUMMARY','Training year: '+m.training_epoch,'Training samples: '+number(m.training_sample_count),'Held-out evaluation samples: '+number(m.heldout_sample_count),'Sample agreement with proxy labels: '+pct(m.sample_proxy_agreement),'Stratum-weighted agreement with proxy labels: '+pct(m.stratum_weighted_holdout_proxy_agreement),'','RESULTS BY CLASS'];
  D.classes.forEach(c=>{const q=m.per_class_proxy_agreement[String(c.code)];if(!q)return;lines.push('',label(c.id),'  Proxy precision: '+pct(q.precision),'  Proxy recall: '+pct(q.recall),'  Held-out sample support: '+number(q.support));});
  lines.push('','HOW TO READ THESE RESULTS','Precision: among pixels predicted as a class, the share matching that class in the proxy labels.','Recall: among proxy-labelled pixels of a class, the share predicted as that class.','Support: number of held-out proxy samples for that class.','','LIMITATIONS','These scores compare predictions with machine-generated WorldCover labels.','They are NOT independently measured ground-truth accuracy.','Evaluation is for held-out 2020 samples; accuracy in other years has not been measured.','Proxy-label errors, masked imagery and sensor or seasonal differences can affect results.','Independent validation: Not established.','Scientific release: Not approved.');
  return lines.join('\r\n')+'\r\n';
 }
 if($('export-model'))$('export-model').addEventListener('click',()=>{const report=modelEvaluationReport();if(report)download($('city').value.toLowerCase()+'-model-evaluation-report.txt',report,'text/plain;charset=utf-8');});

 document.querySelectorAll('nav a').forEach(a=>a.addEventListener('click',()=>{document.querySelectorAll('nav a').forEach(x=>x.classList.remove('active'));a.classList.add('active');}));
 render();
})();
