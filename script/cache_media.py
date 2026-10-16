#!/usr/bin/env python3
"""Optional prefetch; the app also caches curated artwork on demand."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from kerbal.engine import Engine

engine=Engine(discover=False)
assets=list(engine.media.assets)
failed=[]
with ThreadPoolExecutor(max_workers=4) as pool:
    futures={pool.submit(engine.media.fetch,key):key for key in assets}
    for future in as_completed(futures):
        try:future.result()
        except Exception as error:failed.append((futures[future],str(error)))
print(f'{len(assets)-len(failed)}/{len(assets)} publisher images available locally.')
for key,error in failed:print(key+': '+error,file=sys.stderr)
sys.exit(1 if failed else 0)
