"""Finish verified city demos with two bounded local workers and checkpoint reuse."""
from common import *
import argparse,subprocess,os,ctypes
from ctypes import wintypes
from threading import Lock
from concurrent.futures import ThreadPoolExecutor,as_completed

def wait_existing(pid):
 kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];kernel.OpenProcess.restype=wintypes.HANDLE;kernel.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD];kernel.CloseHandle.argtypes=[wintypes.HANDLE]
 handle=kernel.OpenProcess(0x100000,False,pid)
 if not handle:return
 try:
  while kernel.WaitForSingleObject(handle,1000)==258:pass
 finally:kernel.CloseHandle(handle)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--adopt-delhi-pid',type=int);parser.add_argument('--adopt-mumbai-pid',type=int);args=parser.parse_args();folder=Path(__file__).parent;lock=Lock();state={'scope':'Working provisional demonstrations; user explicitly requested faster completion','pid':os.getpid(),'status':'running','concurrency':2,'cities':{},'completed':[],'errors':{},'independent_validation':False};path=folder/'progress.json'
 save(folder/'speed_policy.json',{'authorization':'User requested completion fast','local_city_workers':2,'paid_processing':False,'scientific_deployment_policy_changed':False,'memory_strategy':'Two city workers; geodesic values reused exactly per grid'})
 def update(city,step):
  with lock:state['cities'][city]=step;save(path,state)
 def run(city):
  existing={'delhi':args.adopt_delhi_pid,'mumbai':args.adopt_mumbai_pid}.get(city)
  if existing:
   update(city,'waiting_for_adopted_acquisition');wait_existing(existing)
  log=folder/f'{city}-fast.log'
  with log.open('a',encoding='utf-8') as output:
   for script in ['acquire.py','model_changes.py','verify.py']:
    update(city,script);subprocess.run([sys.executable,str(folder/script),'--city',city],cwd=ROOT,stdout=output,stderr=subprocess.STDOUT,check=True)
  update(city,'provisional_outputs_verified');return city
 with ThreadPoolExecutor(max_workers=2) as pool:
  pending={pool.submit(run,c):c for c in ['delhi','mumbai']}
  for future in as_completed(pending):
   city=pending[future]
   try:
    future.result()
    with lock:state['completed'].append(city);save(path,state)
    print('CITY COMPLETE',city,flush=True)
   except Exception as exc:
    with lock:state['errors'][city]=str(exc);state['cities'][city]='failed_checkpoint_retained';save(path,state)
    print('CITY CHECKPOINT NEEDS RETRY',city,type(exc).__name__,flush=True)
 if state['errors']:
  state['status']='some_city_jobs_failed_checkpoints_retained';save(path,state);raise SystemExit(1)
 state['status']='selected_city_processing_complete';save(path,state)
 subprocess.run([sys.executable,str(folder/'finish.py')],cwd=ROOT,check=True)
 print('THREE_CITY_PROVISIONAL_DELIVERY_COMPLETE',flush=True)
if __name__=='__main__':main()
