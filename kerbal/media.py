"""Curated publisher media, fetched to a private local cache on first use.

No image URL comes from an HTTP request parameter. Only the checked-in manifest
can select remote assets; unknown keys never trigger network or filesystem I/O.
"""
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import struct
import threading
import tempfile
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .files import ManagerError

MANIFEST = Path(__file__).resolve().parent.parent / 'media/catalog.json'
MAX_BYTES = 12 * 1024**2
ALLOWED_HOSTS = {'spacedock.info', 'raw.githubusercontent.com', 'github.com', 'user-images.githubusercontent.com', 'private-user-images.githubusercontent.com', 'camo.githubusercontent.com', 'github-production-user-asset-6210df.s3.amazonaws.com', 'img.youtube.com', 'i.imgur.com', 'imgur.com', 'i.postimg.cc', 'i.ibb.co', 'media.forgecdn.net', 'mediafilez.forgecdn.net', 'cdn.discordapp.com', 'images.steamusercontent.com', 'steamuserimages-a.akamaihd.net'}


def public_url(url):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.hostname not in ALLOWED_HOSTS or parsed.username or parsed.password or parsed.port not in (None,443):
        raise ManagerError('Artwork source is not an approved public image host.')
    for record in socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(record[4][0]).is_global:
            raise ManagerError('Artwork source resolved to a non-public address.')
    return url


class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, public_url(newurl))


def raster_type(data):
    if data.startswith(b'\x89PNG\r\n\x1a\n') and len(data)>=24:
        width,height=struct.unpack('>II',data[16:24])
        if not (0 < width <= 20000 and 0 < height <= 20000 and width*height <= 60_000_000):raise ManagerError('Artwork dimensions exceed the display limit.')
        return 'image/png'
    if data.startswith(b'\xff\xd8\xff'):return 'image/jpeg'
    if data.startswith((b'GIF87a',b'GIF89a')):return 'image/gif'
    if data.startswith(b'RIFF') and data[8:12]==b'WEBP':return 'image/webp'
    raise ManagerError('The artwork source did not return a supported raster image.')


class MediaLibrary:
    def __init__(self, home, manifest=MANIFEST):
        self.root=Path(home)/'media';self.root.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.manifest=Path(manifest)
        data=json.loads(self.manifest.read_text()) if self.manifest.is_file() else {'projects':[]}
        self.projects=data.get('projects',[]);self.by_mod={};self.assets={}
        # Additional reviewed artwork is usable everywhere, without changing the
        # frozen Popular 100 selection or promoting these packages into it.
        extra_file=self.manifest.with_name('additional-projects.json')
        extra=json.loads(extra_file.read_text()).get('projects',[]) if extra_file.is_file() else []
        self.locks={};self.guard=threading.Lock();self.slots=threading.BoundedSemaphore(4)
        for project in [*self.projects,*extra]:
            for identifier in project['members']:
                if identifier in self.by_mod:raise ValueError('Duplicate publisher artwork mapping')
                self.by_mod[identifier]=project
            for asset in project.get('images',[])+([project['mainImage']] if project.get('mainImage') else []):
                expected=hashlib.sha256(asset['url'].encode()).hexdigest()
                if asset['key']!=expected:raise ValueError('Media manifest key mismatch')
                self.assets[asset['key']]=asset

    def summary(self, identifier):
        p=self.by_mod.get(identifier)
        if not p:return None
        def describe(a):
            return {'key':a['key'],'path':'./api/media/'+a['key'],'source':a['source'],'credit':a['credit'],'kind':a['kind'],'alt':a['alt'],'width':a.get('width'),'height':a.get('height')}
        images=[describe(a) for a in p.get('images',[])]
        return {'rank':p['rank'],'primary':p['primary'],'name':p['name'],'images':images,'mainImage':describe(p['mainImage']) if p.get('mainImage') else None,'imageStatus':p.get('imageStatus','unavailable'),'note':p.get('note',''),'downloads':p['downloads'],'checked':p['checked'],'members':p['members']}

    def fetch(self, key):
        if not re.fullmatch(r'[a-f0-9]{64}',key) or key not in self.assets:raise ManagerError('Unknown artwork.')
        target=self.root/(key+'.img')
        if target.is_symlink():raise ManagerError('Invalid artwork cache entry.')
        with self.guard:lock=self.locks.setdefault(key,threading.Lock())
        with lock:
            if target.is_file():
                data=target.read_bytes()
                if len(data)<=MAX_BYTES:
                    expected=self.assets[key].get('contentSha256')
                    if expected and hashlib.sha256(data).hexdigest()!=expected:raise ManagerError('Artwork cache verification failed.')
                    return data,raster_type(data)
                raise ManagerError('Artwork cache entry exceeds the size limit.')
            asset=self.assets[key]
            with self.slots:
                opener=build_opener(PublicRedirect())
                with opener.open(Request(public_url(asset['url']),headers={'User-Agent':'KerbalManager/0.1 (local publisher-art cache)','Accept':'image/png,image/jpeg,image/webp,image/gif'}),timeout=12) as response:
                    public_url(response.url)
                    if int(response.headers.get('Content-Length','0'))>MAX_BYTES:raise ManagerError('Artwork is too large to cache.')
                    data=response.read(MAX_BYTES+1)
            if len(data)>MAX_BYTES:raise ManagerError('Artwork exceeds the cache size limit.')
            mime=raster_type(data)
            expected=asset.get('contentSha256')
            if expected and hashlib.sha256(data).hexdigest()!=expected:raise ManagerError('Publisher artwork changed since it was reviewed.')
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(dir=self.root, prefix=key+'-', suffix='.partial', delete=False) as file:
                    temporary=Path(file.name)
                    file.write(data)
                os.replace(temporary,target)
            finally:
                if temporary:temporary.unlink(missing_ok=True)
            return data,mime
