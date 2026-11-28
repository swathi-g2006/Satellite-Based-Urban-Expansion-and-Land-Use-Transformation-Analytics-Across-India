"""Resume four city demonstrations serially, without scientific-release approval."""
from common import *
import argparse,subprocess,os
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--cities',nargs='+',default=['delhi','mumbai'],choices=['delhi','mumbai','hyderabad','pune']);args=parser.parse_args()
 state={'scope':'User-authorized working provisional demonstration','pid':os.getpid(),'status':'running','completed':[],'independent_validation':False};path=ROOT/'demo/expansion/progress.json';save(path,state)
 for city in args.cities:
  state['current_city']=city;save(path,state)
  try:
   for script in ['acquire.py','model_changes.py','verify.py']:
    state['current_step']=script;save(path,state);subprocess.run([sys.executable,str(Path(__file__).parent/script),'--city',city],cwd=ROOT,check=True)
   state['completed'].append(city);save(path,state)
  except Exception as exc:
   state.update(status='failed_checkpoint_retained',error=str(exc));save(path,state);raise
 state.update(status='four_city_processing_complete',current_city=None,current_step=None);save(path,state)
if __name__=='__main__':main()
