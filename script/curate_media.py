#!/usr/bin/env python3
"""Discover publisher-provided artwork; preserve URLs and review candidates before promotion."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from pathlib import Path
import hashlib
import html
import json
import re
import sys
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / '.local/publisher-pages'
CACHE.mkdir(parents=True, exist_ok=True)


def get(url):
    target = CACHE / (hashlib.sha256(url.encode()).hexdigest() + '.txt')
    if target.exists(): return target.read_text()
    with urlopen(Request(url, headers={'User-Agent': 'KerbalManager/0.1 publisher-media-discovery'}), timeout=15) as response:
        data = response.read(2_000_001)
        if len(data) > 2_000_000: raise ValueError('Page exceeds discovery limit')
        text = data.decode('utf-8', 'replace')
    target.write_text(text)
    return text


class Images(HTMLParser):
    def __init__(self): super().__init__(); self.images=[]
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag=='img' and attrs.get('src'): self.images.append((attrs.get('data-canonical-src',attrs['src']),attrs.get('alt','')))


def image_url(value, page):
    value=html.unescape(value).strip().replace('\\/','/')
    if urlsplit(value).hostname == 'camo.githubusercontent.com':
        try: value=bytes.fromhex(urlsplit(value).path.rsplit('/',1)[-1]).decode()
        except (ValueError, UnicodeError): pass
    if value.startswith('//'):value='https:'+value
    if value.startswith('http://'):value='https://'+value[7:]
    value=urljoin(page,value)
    if 'github.com/' in value and '/blob/' in value:
        value=value.replace('github.com/','raw.githubusercontent.com/',1).replace('/blob/','/',1)
        value=value.split('?',1)[0]
    match=re.search(r'private-user-images\.githubusercontent\.com/\d+/\d+-([a-f0-9-]{36})\.',value)
    if match:value='https://github.com/user-attachments/assets/'+match[1]
    parsed=urlsplit(value)
    if parsed.scheme!='https' or not parsed.hostname or parsed.username:return None
    if any(x in value.lower() for x in ['shields.io','badge','travis-ci','github.com/actions','buymeacoffee','patreon','paypal','donate','flagcounter','visitor','avatars.githubusercontent','opengraph.githubassets','github-profile','license.svg']):return None
    return value


def discover(project):
    candidates=[];errors=[];sources=[]
    def add(value,page,label='',kind='publisher-art'):
        url=image_url(value,page)
        if url and not any(c['url']==url for c in candidates):candidates.append({'url':url,'source':page,'alt':label,'kind':kind})
    sd=project['resources'].get('spacedock')
    if sd:
        match=re.search(r'/mod/(\d+)',sd)
        if match:
            try:
                data=json.loads(get('https://spacedock.info/api/mod/'+match[1]));sources.append(sd)
                if data.get('background'):add(data['background'],sd,'Publisher cover')
                parser=Images();parser.feed(data.get('description_html',''))
                for url,alt in parser.images:add(url,sd,alt)
            except Exception as error:errors.append('SpaceDock: '+str(error))
    repo=project['resources'].get('repository')
    if repo and urlsplit(repo).hostname=='github.com':
        repo=repo.rstrip('/')
        try:
            page=get(repo);sources.append(repo)
            # Read images from the rendered README only, not site navigation or avatars.
            articles=re.findall(r'<article\b[^>]*>(.*?)</article>',page,re.S)
            for article in articles:
                parser=Images();parser.feed(article)
                for url,alt in parser.images:add(url,repo,alt)
            # A small set of repos render README content in JSON on GitHub.
            if not articles:
                raw=re.search(r'"richText":"(.*?)","renderedFileInfo"',page,re.S)
                if raw:
                    parser=Images();parser.feed(json.loads('"'+raw[1]+'"'))
                    for url,alt in parser.images:add(url,repo,alt)
        except Exception as error:errors.append('GitHub: '+str(error))
    project={**project,'candidates':candidates[:16],'sources':sources,'discoveryErrors':errors}
    return project


if __name__=='__main__':
    source=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'media/projects.json'
    projects=json.loads(source.read_text())
    overrides={'astronomers-visual-pack':'AstronomersVisualPack','real-solar-system':'RealSolarSystem','https://github.com/sswelm/ksp-interstellar-extended':'KSPInterstellarExtended','https://github.com/triggerau/alternateresourcepanel':'AlternateResourcePanel'}
    for project in projects:
        preferred=overrides.get(project['key'])
        if preferred:
            m=next(m for m in project['members'] if m['id']==preferred)
            project.update(primary=m['id'],name=m['name'],resources=m['resources'],author=m['author'])
    results=[]
    with ThreadPoolExecutor(max_workers=5) as pool:
        for future in as_completed([pool.submit(discover,p) for p in projects]):
            p=future.result();results.append(p)
            print(p['rank'],p['primary'],len(p['candidates']),'candidates',flush=True)
    results.sort(key=lambda p:p['rank'])
    (ROOT/'.local/media-discovery.json').write_text(json.dumps(results,indent=2))
    print('Discovered artwork for',sum(bool(p['candidates']) for p in results),'of',len(results),'projects',flush=True)
