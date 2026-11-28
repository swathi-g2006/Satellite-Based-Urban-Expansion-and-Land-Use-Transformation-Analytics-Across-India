/* Local-only, paginated PDF export. Canvas preserves the browser's Unicode fonts. */
'use strict';
window.createReviewNotePdf=async function(n){
 const pages=[];let canvas,ctx,y;
 const W=1190,H=1684,left=90,right=W-90,bottom=1510;
 function start(title="Assessment report"){canvas=document.createElement('canvas');canvas.width=W;canvas.height=H;ctx=canvas.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,W,H);ctx.fillStyle='#174d68';ctx.font='bold 24px "Segoe UI", sans-serif';ctx.fillText('INDIA URBAN OBSERVATORY',left,80);ctx.fillStyle='#152b3d';ctx.font='bold 42px "Segoe UI", sans-serif';ctx.fillText(title,left,145);ctx.strokeStyle='#dce4e9';ctx.beginPath();ctx.moveTo(left,175);ctx.lineTo(right,175);ctx.stroke();y=225;}
 function finish(){ctx.fillStyle='#536877';ctx.font='22px "Segoe UI", sans-serif';ctx.fillText('Provisional assessment | '+n.city+' | Page '+(pages.length+1),left,H-65);pages.push(canvas.toDataURL('image/jpeg',0.94).split(',')[1]);}
 function line(text,bold=false){if(y>bottom){finish();start();}ctx.font=(bold?'bold ':'')+'26px "Segoe UI", sans-serif';ctx.fillStyle=bold?'#174d68':'#152b3d';ctx.fillText(text,left,y);y+=38;}
 function paragraph(value,bold=false){ctx.font=(bold?'bold ':'')+'26px "Segoe UI", sans-serif';for(const para of String(value).replace(/\r\n?/g,'\n').split('\n')){let row='';for(const word of para.split(/(\s+)/)){if(row&&ctx.measureText(row+word).width>right-left){line(row.trimEnd(),bold);row='';}for(const ch of word){if(ctx.measureText(row+ch).width>right-left){line(row.trimEnd(),bold);row='';}row+=ch;}}line(row.trimEnd(),bold);}}
 function heading(text){y+=22;paragraph(text,true);}
 const report=n.report||{},classes=report.classes||[],fmt=value=>Number.isFinite(value)?value.toLocaleString('en-IN',{maximumFractionDigits:2}):'Unavailable',pct=value=>Number.isFinite(value)?fmt(value*100)+'%':'Unavailable';
 const label=id=>id.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());
 const palette=['#cb785d','#cba940','#43866a','#87ad63','#568fae','#b6a48b'];
 const epochs=report.epochs||[];
 if(epochs.length!==2||epochs.some(e=>!e))throw new Error('Selected epoch data missing');
 function next(title){finish();start(title);}
 function table(headers,rows,widths){
  const rowHeight=62;
  [headers,...rows].forEach((row,i)=>{let x=left;row.forEach((value,j)=>{ctx.fillStyle=i===0?'#eaf1f5':i%2?'#f6f8fa':'#ffffff';ctx.fillRect(x,y,widths[j],rowHeight);ctx.strokeStyle='#dce4e9';ctx.strokeRect(x,y,widths[j],rowHeight);ctx.fillStyle='#152b3d';ctx.font=(i===0?'bold ':'')+'22px "Segoe UI", sans-serif';ctx.fillText(String(value),x+12,y+38);x+=widths[j];});y+=rowHeight;});y+=20;
 }
 function loadImage(path){return new Promise((resolve,reject)=>{if(!path){reject(new Error('Missing map'));return;}const im=new Image();const timer=setTimeout(()=>reject(new Error('Map timed out')),20000);im.onload=()=>{clearTimeout(timer);resolve(im);};im.onerror=()=>{clearTimeout(timer);reject(new Error('Map unavailable'));};im.src=path;});}
 const maps=await Promise.all(epochs.flatMap(e=>[loadImage(e.preview),loadImage(e.classificationPreview)]));
 start('Selected comparison');paragraph('City: '+n.city+' | Years: '+n.before+' to '+n.after);paragraph('Evidence snapshot: '+n.evidenceSnapshot);
 heading('PROVISIONAL - not independently validated');paragraph('Predicted map differences over the common valid footprint. These are not verified real-world urban growth or error-adjusted areas.');
 const q=report.result;
 if(q){heading('Built-up change analysis');paragraph('Predicted gain: '+fmt(q.built_up_gain_km2)+' km2');paragraph('Predicted loss: '+fmt(q.built_up_loss_km2)+' km2');paragraph('Predicted net change: '+fmt(q.built_up_net_change_km2)+' km2');paragraph('Common valid coverage: '+fmt(q.pair_coverage_pct)+'%');paragraph('90% coverage gate: '+(q.pair_coverage_gate_pass?'PASSED':'FAILED - valid subset only; missing pixels stay masked.'));paragraph('Common valid area: '+fmt(q.common_valid_area_km2)+' km2');
 heading('Land-cover transition matrix (km2)');paragraph('Rows: earlier class. Columns: later class. Uncorrected predicted areas.');
 table(['From / To','BU','CR','WV','OV','WA','BG'],q.transition_matrix_km2.map((row,i)=>[label(classes[i].id),...row.map(fmt)]),[250,125,125,125,125,125,125]);
 paragraph('BU Built-up | CR Cropland | WV Woody vegetation');paragraph('OV Other vegetation | WA Water | BG Bare ground');
 }else paragraph('No generated change analysis is available for this selection.');
 next('Maps: '+n.before+' and '+n.after);
 function mapRow(title,type){heading(title);const boxW=480,boxH=440;const rowY=y+42;epochs.forEach((e,i)=>{const x=left+i*520;ctx.fillStyle='#152b3d';ctx.font='bold 26px "Segoe UI", sans-serif';ctx.fillText(String(e.year),x,y+22);ctx.fillStyle='#283844';ctx.fillRect(x,rowY,boxW,boxH);const im=maps[i*2+type],scale=Math.min(boxW/im.width,boxH/im.height),w=im.width*scale,h=im.height*scale;ctx.drawImage(im,x+(boxW-w)/2,rowY+(boxH-h)/2,w,h);});y=rowY+boxH+20;}
 mapRow('Surface-reflectance imagery',0);mapRow('Predicted land cover - provisional',1);
 classes.forEach((c,i)=>{const x=left+(i%3)*335,yy=y+Math.floor(i/3)*38;ctx.fillStyle=palette[i];ctx.fillRect(x,yy,18,18);ctx.fillStyle='#152b3d';ctx.font='22px "Segoe UI", sans-serif';ctx.fillText(label(c.id),x+28,yy+18);});y+=90;paragraph('Same study envelope; north is up. Grey/dark background is missing imagery or outside the footprint, not a change class.');
 next('Model evaluation and sources');const m=report.model;
 if(m){paragraph('Training year: '+m.training_epoch);paragraph('Training samples: '+fmt(m.training_sample_count)+' | Held-out samples: '+fmt(m.heldout_sample_count));paragraph('Sample agreement with proxy labels: '+pct(m.sample_proxy_agreement));paragraph('Stratum-weighted proxy agreement: '+pct(m.stratum_weighted_holdout_proxy_agreement));heading('Class-level agreement with proxy labels');table(['Class','Precision','Recall','Support'],classes.map(c=>{const v=m.per_class_proxy_agreement[String(c.code)];return[label(c.id),pct(v?.precision),pct(v?.recall),fmt(v?.support)];}),[340,220,220,220]);}
 paragraph('These scores compare predictions with machine-generated WorldCover labels, NOT independent ground-truth accuracy. Accuracy in other years has not been measured.');
 next('Imagery sources and limitations');epochs.forEach(e=>{paragraph(e.year+': '+e.source+' | Valid coverage: '+fmt(e.coverage)+'%');paragraph('Observation dates: '+(e.dates||[]).join(', '));});
 heading('Important limitations');paragraph(report.aoiNote||'Project-defined study envelope, not a municipal boundary.');if(report.seasonNote)paragraph(report.seasonNote);paragraph('Haze, sensor differences, seasonal variation and classification errors can affect gains and losses. Negative net predictions do not prove physical urban decline. Missing pixels remain masked. Scientific release is not approved.');
 next('Review notes');paragraph('City: '+n.city);paragraph('Comparison: '+n.before+' to '+n.after);paragraph('Evidence snapshot: '+n.evidenceSnapshot);
 heading('Review checklist');paragraph('Source and dates inspected: '+(n.sourceInspected?'Yes':'No'));paragraph('Coverage and limitations inspected: '+(n.qualityInspected?'Yes':'No'));
 heading('Observation or follow-up');paragraph(n.note.trim()?n.note:'No note entered. The maps and analytical results above are included automatically.');
 heading('Review status');paragraph('This note records observations only. It does not approve imagery or analytical results.');paragraph('Project results remain provisional. Independent ground-truth accuracy is not established.');finish();
 const enc=new TextEncoder(),parts=[],offsets=[0];let size=0;
 function add(data){const b=typeof data==='string'?enc.encode(data):data;parts.push(b);size+=b.length;}
 function obj(id,data){offsets[id]=size;add(id+' 0 obj\n');add(data);add('\nendobj\n');}
 add('%PDF-1.4\n');obj(1,'<< /Type /Catalog /Pages 2 0 R >>');obj(2,'<< /Type /Pages /Count '+pages.length+' /Kids ['+pages.map((_,i)=>(3+i*3)+' 0 R').join(' ')+'] >>');
 pages.forEach((base64,i)=>{const id=3+i*3;obj(id,'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /XObject << /Im '+(id+1)+' 0 R >> >> /Contents '+(id+2)+' 0 R >>');const raw=atob(base64),jpeg=Uint8Array.from(raw,c=>c.charCodeAt(0));offsets[id+1]=size;add((id+1)+' 0 obj\n<< /Type /XObject /Subtype /Image /Width '+W+' /Height '+H+' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length '+jpeg.length+' >>\nstream\n');add(jpeg);add('\nendstream\nendobj\n');const stream='q 595 0 0 842 0 0 cm /Im Do Q';obj(id+2,'<< /Length '+enc.encode(stream).length+' >>\nstream\n'+stream+'\nendstream');});
 const count=3+pages.length*3,xref=size;add('xref\n0 '+count+'\n0000000000 65535 f \n');for(let i=1;i<count;i++)add(String(offsets[i]).padStart(10,'0')+' 00000 n \n');add('trailer\n<< /Size '+count+' /Root 1 0 R >>\nstartxref\n'+xref+'\n%%EOF\n');const out=new Uint8Array(size);let pos=0;for(const p of parts){out.set(p,pos);pos+=p.length;}return out;
};
