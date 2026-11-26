"""On-demand five-city evidence inventory. Does not approve or deploy releases."""
import json,hashlib,argparse,urllib.request,urllib.parse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'phase_07'))
from release_readiness import readiness as pilot_evidence
PAIRS=[(2010,2015),(2015,2020),(2020,2025),(2025,2026),(2010,2026)]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def local(p):
 path=(ROOT/p).resolve();path.relative_to(ROOT.resolve());return path
def read(p):
 try:
  value=json.loads(p.read_text());return value if isinstance(value,dict) else {}
 except (OSError,ValueError):return {}
def check_dashboard(url):
 parsed=urllib.parse.urlsplit(url)
 if parsed.scheme!='http' or parsed.hostname not in ['127.0.0.1','localhost','::1'] or parsed.username or parsed.password:raise ValueError('Health checks are restricted to local HTTP dashboard addresses')
 try:
  class LocalRedirect(urllib.request.HTTPRedirectHandler):
   def redirect_request(self,req,fp,code,msg,headers,newurl):
    parsed=urllib.parse.urlsplit(newurl)
    if parsed.scheme!='http' or parsed.hostname not in ['127.0.0.1','localhost','::1'] or parsed.username or parsed.password:raise ValueError('Redirect outside local dashboard rejected')
    return super().redirect_request(req,fp,code,msg,headers,newurl)
  with urllib.request.build_opener(LocalRedirect).open(url,timeout=5) as r:
   if urllib.parse.urlsplit(r.url).hostname not in ['127.0.0.1','localhost','::1']:raise ValueError('Dashboard redirected outside localhost')
   body=r.read(100000);return {'reachable':r.status==200 and b'India Urban Observatory' in body,'http_status':r.status,'scope':'One HTTP health observation; not availability or load-test acceptance'}
 except (OSError,ValueError) as e:return {'reachable':False,'error_type':type(e).__name__,'scope':'One health observation, not a historical availability estimate'}
def assess(registry):
 pilot_report,_=pilot_evidence();pilot_ready=pilot_report.get('status')=='ready_for_authorized_packaging' and pilot_report.get('total',0)>0 and pilot_report.get('passed')==pilot_report.get('total')
 cities=[];catalog=read(ROOT/'phase_02/expansion_inventory.json').get('results',[])
 for city in registry['cities']:
  cid=city['city_id'];aoi=local(city['aoi_file']);binding=aoi.is_file() and digest(aoi)==city['aoi_sha256'];provenance=city['aoi_provenance'];origin=local(provenance['source_file']);origin_ok=origin.is_file() and digest(origin)==provenance['source_sha256'];epoch_rows=[]
  for year in city['epochs']:
   variants=[]
   for folder in city['composite_roots']:
    base=local(folder)/str(year);m=read(base/'provenance.json')
    if m and (base/'surface_reflectance.tif').is_file():variants.append(m)
   best=max(variants,key=lambda m:m.get('coverage_pct',0)) if variants else {}
   classification=local(city['classification_root'])/str(year);record=read(classification/'training_record.json');exists=(classification/'land_cover.tif').is_file();bound=exists and record.get('output_sha256',{}).get('land_cover.tif')==digest(classification/'land_cover.tif')
   epoch_rows.append({'year':year,'composite_available':bool(best),'measured_coverage_pct':best.get('coverage_pct'),'coverage_gate_pass':best.get('coverage_gate_pass') is True,'classification_exists':exists,'classification_hash_matches_record':bool(bound),'classification_independently_validated':None,'validation_status':'Not assessed by this inventory'})
  pairs=[{'epochs':[x,y],'candidate_change_summary_exists':(local(city['change_root'])/f'{x}_{y}'/'change_summary.json').is_file()} for x,y in PAIRS]
  catalog_count=sum(row.get('city')==city['name'] and row.get('status')=='complete' for row in catalog)
  status=('pilot_evidence_passed_deployment_review_required' if pilot_ready else 'pilot_validation_required') if cid=='bengaluru' else ('city_preparation_and_validation_required' if pilot_ready else 'waiting_for_validated_bengaluru_pilot')
  if not binding or not origin_ok:status='boundary_integrity_failed'
  cities.append({'city_id':cid,'name':city['name'],'wave':city['wave'],'status':status,'aoi_hash_matches_registry':binding,'aoi_source_hash_matches':origin_ok,'metadata_inventory_epochs':catalog_count if cid!='bengaluru' else 'pilot inventory stored separately','epochs':epoch_rows,'comparisons':pairs,'deployment_enabled':False,'blockers':['Independent city/epoch validation and release review required','Production identity, permissions and operational acceptance not implemented']+(['Validated Bengaluru pilot prerequisite unmet'] if cid!='bengaluru' and not pilot_ready else [])})
 return {'scope':registry['scope'],'mode':'read_only_evidence_inventory','bengaluru_pilot_evidence_passed':pilot_ready,'pilot_gate_passed':pilot_report.get('passed',0),'pilot_gate_total':pilot_report.get('total',0),'cities':cities,'deployment_authorized':False,'automatic_processing_started':False,'paid_requests_made':False,'note':'Coverage metadata and output existence do not establish scientific acceptance. Expansion readiness cannot be inherited from another city.'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--dashboard-url');a=p.parse_args();registry=read(HERE/'pilot_registry.json');report=assess(registry)
 if a.dashboard_url:report['dashboard_health']=check_dashboard(a.dashboard_url)
 (HERE/'rollout_readiness.json').write_text(json.dumps(report,indent=2)+'\n')
 for c in report['cities']:print(c['name'],c['status'],'composites',sum(e['composite_available'] for e in c['epochs']),'classifications',sum(e['classification_exists'] for e in c['epochs']))
 print('Deployment authorized:',report['deployment_authorized'])
if __name__=='__main__':main()
