"""Verify release archive integrity; optionally restore into a new project folder."""
import argparse,json,hashlib,zipfile
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[1]
def safe_name(name):
 p=PurePosixPath(name)
 if not name or p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name or '\x00' in name:raise ValueError('Unsafe archive path')
 return name

def verify(path):
 with zipfile.ZipFile(path) as archive:
  names=archive.namelist()
  if len(names)!=len(set(names)):raise ValueError('Duplicate archive entries')
  for name in names:safe_name(name)
  if archive.getinfo('release_manifest.json').file_size>5_000_000:raise ValueError('Oversized manifest')
  manifest=json.loads(archive.read('release_manifest.json'));files=manifest['files']
  if not isinstance(files,dict) or 'release_manifest.json' in files:raise ValueError('Invalid artifact manifest')
  if set(names)!=set(files)|{'release_manifest.json'}:raise ValueError('Archive entries differ from manifest')
  for name,item in files.items():
   safe_name(name);info=archive.getinfo(name)
   if info.file_size!=item['bytes']:raise ValueError('File size mismatch: '+name)
   h=hashlib.sha256()
   with archive.open(name) as src:
    for block in iter(lambda:src.read(1024*1024),b''):h.update(block)
   if h.hexdigest()!=item['sha256']:raise ValueError('Checksum mismatch: '+name)
 return manifest

def restore(path,target):
 manifest=verify(path);target=Path(target).resolve();target.relative_to(ROOT.resolve())
 if target.exists():raise ValueError('Restore destination must be a new folder; existing content will not be overwritten')
 target.mkdir(parents=True)
 with zipfile.ZipFile(path) as archive:
  for name in archive.namelist():
   dest=target/safe_name(name);dest.resolve().relative_to(target);dest.parent.mkdir(parents=True,exist_ok=True)
   with archive.open(name) as src,dest.open('xb') as out:
    for block in iter(lambda:src.read(1024*1024),b''):out.write(block)
 return manifest

def main():
 p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--restore-to',type=Path);a=p.parse_args();manifest=restore(a.archive,a.restore_to) if a.restore_to else verify(a.archive)
 print(json.dumps({'archive_integrity':'verified','release_id':manifest.get('release_id'),'artifact_count':len(manifest['files']),'restored_to':str(a.restore_to) if a.restore_to else None,'note':'Integrity verification is not scientific approval or publisher authorization.'},indent=2))
if __name__=='__main__':main()
