"""Persistent drafts and guarded publication into managed profile ship folders."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import uuid
from .craft import CraftDocument
from .parts import PartIndex, safe_file
from ..files import ManagerError, operation_lock, check_space


def digest(data):return hashlib.sha256(data).hexdigest()
def encode(data):return base64.b64encode(data).decode('ascii')
def decode(data):return base64.b64decode(data,validate=True)


def atomic_write(file,data):
    temporary=None
    try:
        with tempfile.NamedTemporaryFile(dir=file.parent,prefix='.studio-',delete=False) as out:
            temporary=Path(out.name);out.write(data);out.flush();os.fsync(out.fileno())
        os.replace(temporary,file)
    finally:
        if temporary:temporary.unlink(missing_ok=True)


class StudioService:
    def __init__(self,engine):
        self.engine=engine;self.home=engine.home/'studio';self.indices={};self.guard=threading.RLock()
        for name in ('drafts','revisions','cache'):(self.home/name).mkdir(parents=True,exist_ok=True,mode=0o700)

    def index(self,profile_id):
        p=self.engine.profile(profile_id)
        with self.guard:
            index=self.indices.get(p['id'])
            if index is None or index.root!=Path(p['path']).resolve():
                ownership={}
                from ..files import read_json
                registry=read_json(Path(p['path'])/'CKAN/registry.json')
                for identifier,item in registry.get('installed_modules',{}).items():
                    for file in item.get('installed_files',{}):ownership[file.replace('\\','/')]=identifier
                index=PartIndex(Path(p['path']),ownership);self.indices[p['id']]=index
            index.scan();return index

    def catalog(self,profile_id):return self.index(profile_id).result()

    def model(self,profile_id,part_id):
        from .models import model_scene
        index=self.index(profile_id)
        if part_id not in index.parts:raise ManagerError('This part is not installed in the selected profile.')
        key=digest((str(index.root)+index.signature+part_id+'scene-v1').encode())
        cache=self.home/'cache'/(key+'.json')
        if cache.is_file() and not cache.is_symlink():return json.loads(cache.read_text())
        scene=model_scene(index,part_id);atomic_write(cache,json.dumps(scene,allow_nan=False).encode());return scene

    def texture(self,profile_id,asset_id):
        from .textures import texture_image
        file=self.index(profile_id).asset(asset_id)
        if file.suffix.lower() not in {'.png','.jpg','.jpeg','.dds'}:raise ManagerError('This asset is not a supported texture.')
        if file.stat().st_size>64*1024**2:raise ManagerError('Texture input is too large.')
        data=file.read_bytes();key=digest(data+b'texture-v1');cache=self.home/'cache'/(key+'.png')
        if cache.is_file() and not cache.is_symlink():return cache.read_bytes(),'image/png'
        image,mime=texture_image(data)
        if mime=='image/png':atomic_write(cache,image)
        return image,mime

    def ship_paths(self,profile_id):
        p=self.engine.profile(profile_id);root=Path(p['path']).resolve();ships={};destinations={}
        roots=[('Ships/VAB','VAB · profile'),('Ships/SPH','SPH · profile')]
        saves=root/'saves'
        if saves.is_dir() and not saves.is_symlink():
            for save in sorted(saves.iterdir()):
                if save.is_dir() and not save.is_symlink():
                    for facility in ('VAB','SPH'):roots.append((str(save.relative_to(root)/'Ships'/facility),save.name+' / '+facility))
        for relative,label in roots:
            folder=root/relative
            if any((root.joinpath(*Path(relative).parts[:i])).is_symlink() for i in range(1,len(Path(relative).parts)+1)):continue
            key=digest((profile_id+':'+relative).encode())[:24];destinations[key]={'path':folder,'id':key,'label':label,'facility':Path(relative).name}
            if folder.is_dir():
                for file in sorted(folder.glob('*.craft')):
                    try:safe_file(file,root)
                    except ManagerError:continue
                    ship_id=digest((profile_id+':'+str(file.relative_to(root))).encode())[:24]
                    ships[ship_id]={'path':file,'id':ship_id,'name':file.stem,'facility':Path(relative).name,'location':label,'destination':key,'bytes':file.stat().st_size}
        return ships,destinations

    def ships(self,profile_id):
        ships,destinations=self.ship_paths(profile_id)
        drafts=[]
        for file in (self.home/'drafts').glob('*.json'):
            try:
                data=json.loads(file.read_text())
                if data['profile']==profile_id:drafts.append({'id':data['id'],'name':CraftDocument(decode(data['history'][data['cursor']])).summary()['name'],'revision':data['revision']})
            except (OSError,ValueError,KeyError,ManagerError):continue
        return {'ships':[{k:v for k,v in ship.items() if k!='path'} for ship in ships.values()],'destinations':[{k:v for k,v in d.items() if k!='path'} for d in destinations.values()],'drafts':drafts}

    def create(self,profile_id,data,source=None):
        self.engine.profile(profile_id);CraftDocument(data)
        record={'id':uuid.uuid4().hex,'profile':profile_id,'revision':0,'source':source,'sourceDigest':digest(data) if source else None,'indexSignature':self.index(profile_id).signature,'history':[encode(data)],'cursor':0}
        self.persist(record);return self.response(record)

    def open(self,profile_id,ship_id):
        ships,_=self.ship_paths(profile_id)
        if ship_id not in ships:raise ManagerError('This ship is not available in the selected profile.')
        file=ships[ship_id]['path']
        if file.stat().st_size>16*1024**2:raise ManagerError('Craft file exceeds the Studio size limit.')
        return self.create(profile_id,file.read_bytes(),ship_id)

    def new(self,profile_id,facility):
        if facility not in ('VAB','SPH'):raise ManagerError('Choose VAB or SPH.')
        version=self.engine.profile(profile_id)['version']
        return self.create(profile_id,f'ship = Untitled\nversion = {version}\ndescription = \ntype = {facility}\nsize = 0,0,0\n'.encode())

    def load(self,profile_id,draft_id,revision=None):
        self.engine.profile(profile_id)
        if not re.fullmatch(r'[a-f0-9]{32}',draft_id):raise ManagerError('Unknown Studio draft.')
        file=self.home/'drafts'/(draft_id+'.json')
        if file.is_symlink() or not file.is_file():raise ManagerError('Studio draft was not found.')
        record=json.loads(file.read_text())
        if record['profile']!=profile_id:raise ManagerError('This draft belongs to a different profile.')
        if revision is not None and int(revision)!=record['revision']:raise ManagerError('The draft changed. Reload it before editing or saving.')
        return record

    def persist(self,record):atomic_write(self.home/'drafts'/(record['id']+'.json'),json.dumps(record,ensure_ascii=False,allow_nan=False).encode())

    def response(self,record):
        p=self.engine.profile(record['profile']);craft=CraftDocument(decode(record['history'][record['cursor']])).summary()
        index=self.index(p['id']);missing=sorted({i['part'] for i in craft['instances'] if i['part'] not in index.parts})
        craft['displayName']=getattr(index,'localized',{}).get(craft['name'],craft['name'])
        return {k:record[k] for k in ('id','profile','revision','source','sourceDigest','indexSignature')}|{'craft':craft,'canUndo':record['cursor']>0,'canRedo':record['cursor']<len(record['history'])-1,'canSave':bool(p.get('managed')),'missingParts':missing,'issues':craft['issues']+(['Part definitions changed; reopen the ship before publishing.'] if index.signature!=record['indexSignature'] else [])}

    def draft(self,profile_id,draft_id):
        with self.guard:return self.response(self.load(profile_id,draft_id))

    def command(self,profile_id,draft_id,revision,command):
        with self.guard:
            record=self.load(profile_id,draft_id,revision);index=self.index(profile_id)
            if index.signature!=record['indexSignature']:raise ManagerError('Installed parts changed. Reopen the ship before editing.')
            if not isinstance(command,dict):raise ManagerError('Expected a Studio command.')
            kind=command.get('type')
            if kind in ('undo','redo'):
                cursor=record['cursor']+(-1 if kind=='undo' else 1)
                if not 0<=cursor<len(record['history']):raise ManagerError('No further '+kind+' is available.')
                record['cursor']=cursor
            else:
                craft=CraftDocument(decode(record['history'][record['cursor']]))
                result=craft.apply(command,index.parts)
                record['history']=record['history'][:record['cursor']+1]+[encode(result)]
                record['history']=record['history'][-51:];record['cursor']=len(record['history'])-1
            record['revision']+=1;self.persist(record);return self.response(record)

    def export(self,profile_id,draft_id,revision):
        with self.guard:
            record=self.load(profile_id,draft_id,revision)
            return decode(record['history'][record['cursor']])

    def save(self,profile_id,draft_id,revision,destination_id,filename,overwrite_digest=None):
        with self.guard:
            if not self.engine.job_lock.acquire(blocking=False):raise ManagerError('Wait for the current mod operation to finish.')
            try:
                with operation_lock(self.engine.home):
                    p,root=self.engine.writable(profile_id);record=self.load(profile_id,draft_id,revision)
                    if self.index(profile_id).signature!=record['indexSignature']:raise ManagerError('Installed parts changed. Reopen the ship before saving.')
                    data=decode(record['history'][record['cursor']]);craft=CraftDocument(data)
                    if not craft.nodes:raise ManagerError('Add a root part before saving a ship.')
                    ships,destinations=self.ship_paths(profile_id)
                    if record.get('source'):
                        source=ships.get(record['source'])
                        if source is None or digest(source['path'].read_bytes())!=record['sourceDigest']:raise ManagerError('The original ship changed. Reopen it to avoid overwriting newer work.')
                    if destination_id not in destinations:raise ManagerError('Choose a ship folder in this profile.')
                    if not isinstance(filename,str) or not re.fullmatch(r'[\w ()+.-]{1,120}',filename) or filename.startswith('.') or '..' in filename:raise ManagerError('Choose a simple ship filename without folders.')
                    if not filename.lower().endswith('.craft'):filename+='.craft'
                    folder=destinations[destination_id]['path'];folder.mkdir(parents=True,exist_ok=True)
                    for current in [folder,*folder.parents]:
                        if current==root:break
                        if current.is_symlink():raise ManagerError('Ship folders cannot contain symbolic links.')
                    target=folder/filename
                    if target.is_symlink():raise ManagerError('Cannot replace a symbolic link.')
                    check_space(self.engine.home,len(data)*3)
                    if target.exists():
                        previous=safe_file(target,root).read_bytes()
                        if not overwrite_digest or digest(previous)!=overwrite_digest:raise ManagerError('A ship already exists with this name. Choose another name or review its current revision.')
                        backup=self.home/'revisions'/(uuid.uuid4().hex+'.craft');atomic_write(backup,previous)
                        if digest(target.read_bytes())!=overwrite_digest:raise ManagerError('The destination changed before saving.')
                        atomic_write(target,data)
                    else:
                        if overwrite_digest:raise ManagerError('The overwrite destination no longer exists.')
                        temporary=None
                        try:
                            with tempfile.NamedTemporaryFile(dir=folder,prefix='.studio-',delete=False) as out:
                                temporary=Path(out.name);out.write(data);out.flush();os.fsync(out.fileno())
                            # link is atomic no-clobber publication of our completed temporary inode.
                            os.link(temporary,target)
                        except FileExistsError as error:raise ManagerError('A ship with this name appeared while saving. Choose another name.') from error
                        finally:
                            if temporary:temporary.unlink(missing_ok=True)
                    return {'filename':filename,'digest':digest(data),'bytes':len(data),'revision':record['revision']}
            finally:self.engine.job_lock.release()
