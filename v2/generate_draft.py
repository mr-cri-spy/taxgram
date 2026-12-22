"""Generate a private reviewer-assisted draft from source documents only."""
import argparse, json, os
from pathlib import Path
from mfj_adapter import extract, normalize
from draft import generate

def main():
 p=argparse.ArgumentParser()
 p.add_argument('archive',help='Private source archive')
 p.add_argument('review',help='Private reviewed decisions JSON')
 p.add_argument('output',help='New private output file')
 p.add_argument('--confirm-distinct',action='store_true')
 a=p.parse_args()
 try:
  facts=normalize(extract(a.archive),a.confirm_distinct)
  review=json.loads(Path(a.review).read_text())
  result=generate(facts,review)
  # Never overwrite an existing file. Restrict access from creation.
  fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  with os.fdopen(fd,'w') as f:json.dump(result,f,indent=2)
  print('Private reviewer-assisted draft written.')
 except (ValueError,KeyError,OSError) as e:
  p.exit(1,'Draft held: '+str(e)+'\\n')
if __name__=='__main__':main()
