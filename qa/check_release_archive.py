import sys,json,hashlib,zipfile,tempfile
from pathlib import Path
sys.path.insert(0,'phase_07');from verify_release import verify,restore
with tempfile.TemporaryDirectory(dir='qa') as td:
 r=Path(td);payload=b'synthetic artifact only';name='fixture/data.txt';manifest={'release_id':'synthetic-fixture','files':{name:{'sha256':hashlib.sha256(payload).hexdigest(),'bytes':len(payload)}}}
 def build(path,names):
  with zipfile.ZipFile(path,'w') as z:
   for n,b in names:z.writestr(n,b)
 build(r/'valid.zip',[(name,payload),('release_manifest.json',json.dumps(manifest))]);assert verify(r/'valid.zip')['release_id']=='synthetic-fixture';restore(r/'valid.zip',r/'restored');assert (r/'restored'/name).read_bytes()==payload
 try:restore(r/'valid.zip',r/'restored');raise AssertionError('Overwriting existing restore was allowed')
 except ValueError:pass
 build(r/'tampered.zip',[(name,b'X'*len(payload)),('release_manifest.json',json.dumps(manifest))])
 try:verify(r/'tampered.zip');raise AssertionError('Tampering was accepted')
 except ValueError:pass
 build(r/'traversal.zip',[('../escape.txt',payload),('release_manifest.json',json.dumps(manifest))])
 try:verify(r/'traversal.zip');raise AssertionError('Traversal was accepted')
 except ValueError:pass
print('PASS: valid archive restore, checksum tampering rejection, unsafe path rejection and overwrite prevention.')
