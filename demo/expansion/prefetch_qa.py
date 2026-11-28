"""Prefetch independent QA crops into verified caches without racing active downloads."""
from common import *
from acquire import platform,keys
import argparse,os

def main():
 p=argparse.ArgumentParser();p.add_argument('--city',choices=['delhi','mumbai'],required=True);p.add_argument('--years',nargs='+',type=int,default=[2020,2025,2026]);args=p.parse_args();c=config(args.city);base=ROOT/f'demo/expansion/{args.city}'
 for year in args.years:
  items=[f for f in catalog(args.city,year) if platform(f) in ['LANDSAT_8','LANDSAT_9'] and f['id'].endswith('T1')];items.sort(key=lambda f:f['properties'].get('eo:cloud_cover',100));count=0
  for f in items:
   target=base/f'qa/{f["id"]}.tif'
   if target.exists():continue
   verified=crop(f,'landsat-c2-l2',keys(f)[-3:],c['grid']['bounds'],(512,512),c['grid']['crs'],base/f'qa_prefetch/{f["id"]}.tif');target.parent.mkdir(exist_ok=True)
   try:os.link(verified,target)
   except FileExistsError:pass
   count+=1
  print('QA PREFETCH COMPLETE',args.city,year,'new_crops',count,flush=True)
 print('QA_LOOKAHEAD_FINISHED',args.city,flush=True)
if __name__=='__main__':main()
