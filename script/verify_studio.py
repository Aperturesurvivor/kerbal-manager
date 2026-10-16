#!/usr/bin/env python3
"""Read-only checks of local game assets; no game data is copied into source."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from kerbal.studio.craft import CraftDocument
from kerbal.studio.models import decode_mu

parser=argparse.ArgumentParser();parser.add_argument('root',type=Path);parser.add_argument('--report',type=Path)
args=parser.parse_args();root=args.root.expanduser().resolve();report={'craft':{'exact':0,'errors':[],'issues':{}},'models':{'versions':{},'decoded':0,'errors':[]}}
issues=Counter();versions=Counter()
for base in ('Ships','saves'):
    for file in (root/base).rglob('*.craft'):
        if file.is_symlink():continue
        try:
            data=file.read_bytes();craft=CraftDocument(data)
            if craft.to_bytes()!=data:raise ValueError('No-op bytes differ')
            report['craft']['exact']+=1;issues.update(craft.validate())
        except Exception as error:report['craft']['errors'].append({'file':str(file.relative_to(root)),'error':str(error)})
for file in (root/'GameData').rglob('*.mu'):
    if file.is_symlink():continue
    try:
        scene=decode_mu(file.read_bytes());report['models']['decoded']+=1;versions[scene['version']]+=1
    except Exception as error:report['models']['errors'].append({'file':str(file.relative_to(root)),'error':str(error)})
report['craft']['issues']=dict(issues);report['models']['versions']=dict(versions)
if args.report:
    args.report.parent.mkdir(parents=True,exist_ok=True);args.report.write_text(json.dumps(report,indent=2))
print(json.dumps({'craftExact':report['craft']['exact'],'craftErrors':len(report['craft']['errors']),'modelsDecoded':report['models']['decoded'],'modelErrors':len(report['models']['errors']),'versions':dict(versions),'firstModelErrors':report['models']['errors'][:8]},indent=2))
sys.exit(1 if report['craft']['errors'] else 0)
