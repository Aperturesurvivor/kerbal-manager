#!/usr/bin/env python3
"""Package the generated source artwork into the native macOS icon sizes."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parent.parent
source=root/'native/Assets/AppIcon-source.png'
iconset=root/'.build/AppIcon.iconset';iconset.mkdir(parents=True,exist_ok=True)
output=root/'.build/AppIcon.icns'
if not output.exists() or output.stat().st_mtime < source.stat().st_mtime:
    for size in (16,32,128,256,512):
        for scale in (1,2):
            pixels=size*scale
            name=f'icon_{size}x{size}'+('@2x' if scale==2 else '')+'.png'
            subprocess.run(['/usr/bin/sips','--resampleHeightWidth',str(pixels),str(pixels),str(source),'--out',str(iconset/name)],check=True,stdout=subprocess.DEVNULL)
    subprocess.run(['/usr/bin/iconutil','-c','icns',str(iconset),'-o',str(output)],check=True)
favicon=root/'web/assets/app-icon.png'
if not favicon.exists() or favicon.stat().st_mtime<source.stat().st_mtime:
    subprocess.run(['/usr/bin/sips','--resampleHeightWidth','128','128',str(source),'--out',str(favicon)],check=True,stdout=subprocess.DEVNULL)
print('Native icon packaged.')
