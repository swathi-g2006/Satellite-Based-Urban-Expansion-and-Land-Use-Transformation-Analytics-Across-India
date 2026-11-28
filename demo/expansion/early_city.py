"""Overlap a city's first three map/transition outputs with later imagery acquisition."""
from common import *
import argparse,os

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--city',choices=['delhi','mumbai'],required=True);city=parser.parse_args().city;base=ROOT/f'demo/expansion/{city}';state=base/'early_processing.json'
 save(state,{'pid':os.getpid(),'status':'waiting_for_2020_composite','city':city})
 while not all((base/f'imagery/{y}/provenance.json').exists() for y in [2010,2015,2020]):
  scope=read(ROOT/'demo/expansion/active_scope.json')
  if city not in scope['new_processing']:return
  time.sleep(5)
 from acquire import acquire_proxy
 import model_changes as mc
 from verify import verify
 save(state,{'pid':os.getpid(),'status':'proxy_labels_and_model','city':city});acquire_proxy(city);model,record=mc.train(city)
 save(state,{'pid':os.getpid(),'status':'first_three_maps','city':city});mc.predict(city,model,record,years=[2010,2015,2020]);mc.PAIRS=[(2010,2015),(2015,2020)];mc.changes(city);verify(city,years=[2010,2015,2020],partial=True)
 save(state,{'pid':os.getpid(),'status':'first_three_maps_and_two_comparisons_verified','city':city});print('EARLY_CITY_OUTPUTS_COMPLETE',city,flush=True)
if __name__=='__main__':main()
