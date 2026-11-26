"""Aggregate public 10m interpretation candidates to frozen 30m reference units."""
import sys,json,csv,math,re
from pathlib import Path
from collections import defaultdict,Counter
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'.runtime/geospatial'))
from pyproj import Transformer
source=R/'phase_02/reference_cache/geowiki_2015/bengaluru_2015_candidates.csv'
if not source.exists():raise SystemExit('Verified global reference extraction must finish first.')
G=json.loads((R/'phase_02/pixel_coverage_results.json').read_text())['grid'];forward=Transformer.from_crs('EPSG:4326',G['crs'],always_xy=True);inverse=Transformer.from_crs(G['crs'],'EPSG:4326',always_xy=True);left,bottom,right,top=G['bounds'];points=defaultdict(list)
MAP={'urbanbuiltup':1,'builtup':1,'urban':1,'crops':2,'crop':2,'tree':3,'trees':3,'shrub':3,'shrubs':3,'grassland':4,'grass':4,'water':5,'bare':6}
with source.open(newline='',encoding='utf-8') as f:
 for row in csv.DictReader(f):
  x,y=forward.transform(float(row['center_x']),float(row['center_y']));key=(round(x,3),round(y,3));label=MAP.get(re.sub('[^a-z]','',row['class_name'].lower()));points[key].append((label,row['sampleid'],row['class_name']))
cells={};conflicts=0
for (x,y),labels in points.items():
 known={v[0] for v in labels};code=next(iter(known)) if len(known)==1 else None
 if len(known)>1:conflicts+=1
 clusters={v[1] for v in labels};names={v[2] for v in labels}
 for row in range(math.floor((top-(y+5))/30),math.floor((top-(y-5))/30)+1):
  for col in range(math.floor((x-5-left)/30),math.floor((x+5-left)/30)+1):
   if not 0<=row<G['height'] or not 0<=col<G['width']:continue
   xl=left+col*30;yt=top-row*30;area=max(0,min(x+5,xl+30)-max(x-5,xl))*max(0,min(y+5,yt)-max(y-5,yt-30))
   if area<=1e-5:continue
   cell=cells.setdefault((row,col),{'area':0,'class_area':defaultdict(float),'clusters':set(),'names':set()});cell['area']+=area;cell['class_area'][code]+=area;cell['clusters']|=clusters;cell['names']|=names
features=[];counts=Counter()
for (row,col),cell in sorted(cells.items()):
 if cell['area']>900.05:raise ValueError('Overlapping reference footprints need manual resolution')
 known={k:v for k,v in cell['class_area'].items() if k is not None};best=max(known,key=known.get) if known else None;dominant=known[best]/900 if best else 0;coverage=cell['area']/900;proposal=best if coverage>=.9 and dominant>=.6 else None
 if proposal:counts[proposal]+=1
 x=left+col*30;y=top-row*30;coords=[list(inverse.transform(xx,yy)) for xx,yy in [(x,y-30),(x+30,y-30),(x+30,y),(x,y),(x,y-30)]]
 features.append({'type':'Feature','geometry':{'type':'Polygon','coordinates':[coords]},'properties':{'sample_id':f'geowiki-2015-r{row}-c{col}','aoi_id':'bengaluru','epoch':2015,'grid_row':row,'grid_col':col,'proposed_class_code':proposal,'reference_coverage_fraction':coverage,'dominant_cover_fraction':dominant,'source_cluster_ids':sorted(cell['clusters']),'source_class_names':sorted(cell['names']),'evidence_source':'https://zenodo.org/records/14871660','evidence_acquisition_date':None,'source_reference_year':2015,'rights_reference':'CC-BY-4.0; attribution retained in source metadata','reference_version':'Geo-Wiki 14871660 v1','review_status':'pending_date_taxonomy_and_sampling_review','accepted_for_training':False}})
out=R/'phase_02/reference_candidates';out.mkdir(exist_ok=True);(out/'bengaluru_geowiki_2015_30m.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features},indent=2)+'\n')
report={'source_points':sum(len(x) for x in points.values()),'unique_10m_centers':len(points),'conflicting_centers':conflicts,'candidate_30m_units':len(features),'dominant_30m_candidate_class_counts':dict(counts),'accepted_labels':0,'all_six_classes_have_50_candidates':all(counts[k]>=50 for k in range(1,7)),'limitations':['Source provides reference year, not acquisition dates; January-March suitability unresolved','10m footprints assumed aligned to local Sentinel-2 UTM grid as described by source; geometry needs review','Clustered source points are not independent evaluation samples','No dataset split or inclusion probabilities fabricated','Training-reference CSV remains unchanged']};(out/'bengaluru_2015_assessment.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
