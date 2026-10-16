"""Read-only part definitions and an opaque, profile-contained asset index."""
import hashlib
import math
from pathlib import Path
import threading
from .config import ConfigDocument, MAX_INPUT
from .craft import vector
from ..files import ManagerError

# Only modules with understood static placement/default state are admitted.
STATIC_MODULES=set('ModuleCommand ModuleSAS ModuleReactionWheel ModuleDataTransmitter ModuleScienceExperiment ModuleScienceContainer ModuleCargoPart ModuleInventoryPart ModuleAnimateGeneric ModuleLight ModuleColorChanger FlagDecal ModuleTripLogger ModuleKerbNetAccess ModuleLiftingSurface ModuleControlSurface ModuleGimbal ModuleEngines ModuleEnginesFX ModuleAlternator ModuleSurfaceFX ModuleJettison FXModuleAnimateThrottle ModuleDecouple ModuleAnchoredDecoupler ModuleDockingNode ModuleDeployableSolarPanel ModuleDeployableAntenna ModuleDeployableRadiator ModuleActiveRadiator ModuleAeroSurface ModuleWheelBase ModuleWheelSuspension ModuleWheelSteering ModuleWheelMotor ModuleWheelBrakes ModuleWheelDamage ModuleWheelDeployment ModuleTestSubject ModuleGenerator ModuleResourceConverter ModuleResourceHarvester ModuleResourceIntake ModuleOverheatDisplay ModuleCoreHeat ModuleConductionMultiplier ModuleExperienceManagement ModuleFuelJettison ModuleRCS ModuleRCSFX ModuleAblator ModuleParachute ModuleSeeThroughObject ModuleScienceLab ModuleScienceConverter ModuleAsteroid ModuleAsteroidResource ModuleAsteroidInfo ModuleAsteroidDrill'.split())


def safe_file(candidate,root):
    candidate=Path(candidate);root=Path(root).resolve()
    try:relative=candidate.relative_to(root)
    except ValueError:raise ManagerError('Asset is outside this profile.')
    current=root
    for piece in relative.parts:
        if piece in {'..','.'}:raise ManagerError('Invalid asset path.')
        current=current/piece
        if current.is_symlink():raise ManagerError('Symbolic-link assets are not supported.')
    if not candidate.resolve().is_relative_to(root) or not candidate.is_file():raise ManagerError('Part asset is missing or outside this profile.')
    return candidate


def numeric(value,default=0):
    try:
        result=float(value)
        return result if math.isfinite(result) and abs(result)<1e12 else default
    except (ValueError,TypeError):return default


class PartIndex:
    def __init__(self,root,ownership):
        self.root=Path(root).resolve();self.gamedata=self.root/'GameData';self.ownership=ownership
        self.parts={};self.assets={};self.signature='';self.issues=[];self.lock=threading.RLock()

    def stamp(self):
        digest=hashlib.sha256()
        if self.gamedata.is_symlink():raise ManagerError('GameData is a symbolic link.')
        for file in sorted(self.gamedata.rglob('*')):
            if file.is_symlink():digest.update(('symlink:'+str(file)).encode());continue
            if file.is_file() and file.suffix.lower() in {'.cfg','.mu','.dds','.png','.jpg','.jpeg','.tga','.mbm','.cache','.sha'}:
                s=file.stat();digest.update(f'{file.relative_to(self.root)}:{s.st_size}:{s.st_mtime_ns}:{s.st_ino}\n'.encode())
        return digest.hexdigest()

    def scan(self):
        with self.lock:
            signature=self.stamp()
            if signature==self.signature:return self.result()
            parts={};assets={};issues=[];documents=[];localized={}
            for file in sorted(self.gamedata.rglob('*.cfg')):
                try:
                    safe_file(file,self.root)
                    if file.stat().st_size>MAX_INPUT:raise ManagerError('Configuration exceeds the size limit.')
                    doc=ConfigDocument.parse(file.read_bytes());documents.append((file,doc))
                    for loc in doc.root.children('Localization'):
                        for language in loc.children('en-us'):
                            for item in language.entries:
                                if hasattr(item,'text'):localized[item.name]=item.text
                except (OSError,ManagerError) as error:issues.append({'source':str(file.relative_to(self.root)),'message':str(error)})
            def local(value):return localized.get(value,value)
            def add_asset(candidate):
                file=safe_file(candidate,self.root)
                key=hashlib.sha256((str(self.root)+'/'+str(file.relative_to(self.root))).encode()).hexdigest()
                assets[key]=file;return key
            for file,doc in documents:
                for node in doc.root.children('PART'):
                    name=node.get('name')
                    if not name:continue
                    problems=[];scale=numeric(node.get('rescaleFactor','1'),1)
                    models=[]
                    refs=node.children('MODEL')
                    if not refs:
                        mesh=node.get('mesh','model.mu')
                        refs=[None]
                    for ref in refs:
                        try:
                            if ref:
                                model=ref.get('model','')
                                candidate=self.gamedata/(model if model.lower().endswith('.mu') else model+'.mu')
                                position=[x*scale for x in vector(ref.get('position','0,0,0'),3,None)]
                                rotation=vector(ref.get('rotation','0,0,0'),3,None)
                                model_scale=[x*scale for x in vector(ref.get('scale','1,1,1'),3,None)]
                            else:
                                candidate=file.parent/mesh;position=[0,0,0];rotation=[0,0,0];model_scale=[scale]*3
                            models.append({'asset':add_asset(candidate),'position':position,'rotation':rotation,'scale':model_scale,'textures':{t.text.split(',')[0].strip():t.text.split(',')[1].strip() for t in ref.values('texture') if len(t.text.split(','))==2} if ref else {}})
                        except (OSError,ManagerError) as error:problems.append(str(error))
                    nodes=[]
                    for v in node.entries:
                        if not hasattr(v,'text') or not (v.name.startswith('node_stack_') or v.name=='node_attach'):continue
                        try:
                            coords=[float(x.strip()) for x in v.text.split(',')]
                            if len(coords)<6 or any(not math.isfinite(x) for x in coords):raise ValueError()
                            nodes.append({'name':v.name.removeprefix('node_stack_') if v.name!='node_attach' else 'srfAttach','position':[x*scale for x in coords[:3]],'direction':coords[3:6],'size':int(coords[6]) if len(coords)>6 else 0,'type':'surface' if v.name=='node_attach' else 'stack'})
                        except ValueError:problems.append('An attachment node is malformed.')
                    modules=[m.get('name','') for m in node.children('MODULE')]
                    unknown=sorted(set(modules)-STATIC_MODULES)
                    if unknown:problems.append('Placement requires unsupported modules: '+', '.join(unknown))
                    relative=str(file.relative_to(self.root));source=file.relative_to(self.gamedata).parts[0]
                    owner=self.ownership.get(relative)
                    part={'id':name,'title':local(node.get('title',name)),'description':local(node.get('description','')),'category':node.get('category','Other'),'source':source,'sourceMod':owner,'mass':numeric(node.get('mass')),'cost':numeric(node.get('cost')),'models':models,'nodes':nodes,'resources':[{'name':r.get('name',''),'amount':numeric(r.get('amount')),'maxAmount':numeric(r.get('maxAmount'))} for r in node.children('RESOURCE')],'modules':modules,'variants':bool(node.children('MODULE') and 'ModulePartVariants' in modules),'placementAllowed':bool(models) and not problems,'fidelity':'raw','issues':problems,'configAsset':add_asset(file)}
                    part['template']='\n'.join(doc.text[child.start:child.end] for child in node.children() if child.name in {'MODULE','RESOURCE'})
                    if name in parts:
                        parts[name]['placementAllowed']=False;parts[name]['issues'].append('Duplicate installed part definition.');continue
                    parts[name]=part
                    if len(parts)>30000:raise ManagerError('Installed part count exceeds the Studio limit.')
            # Texture IDs are registered, but only raster/model handlers can serve them.
            for file in self.gamedata.rglob('*'):
                if file.suffix.lower() in {'.dds','.png','.jpg','.jpeg','.tga','.mbm'}:
                    try:add_asset(file)
                    except (ManagerError,OSError):pass
            self.parts,self.assets,self.signature,self.issues=parts,assets,signature,issues
            self.localized=localized
            return self.result()

    def result(self):return {'parts':[{k:v for k,v in part.items() if k!='template'} for part in self.parts.values()],'signature':self.signature,'issues':self.issues,'fidelity':'Raw definitions; ModuleManager patches are not evaluated.'}

    def asset(self,asset_id):
        if asset_id not in self.assets:raise ManagerError('Unknown Studio asset.')
        return safe_file(self.assets[asset_id],self.root)

    def asset_id(self,file):
        candidate=safe_file(file,self.root)
        return next((key for key,value in self.assets.items() if value==candidate),None)

    def definition_bytes(self,part_id):
        part=self.parts.get(part_id)
        if not part:raise ManagerError('This part is not installed in this profile.')
        doc=ConfigDocument.parse(self.asset(part['configAsset']).read_bytes())
        node=next((n for n in doc.root.children('PART') if n.get('name')==part_id),None)
        if not node:raise ManagerError('Part definitions changed. Reload the Studio.')
        return doc,node
