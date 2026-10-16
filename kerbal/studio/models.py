"""Bounded, read-only MU scene decoder. Coordinates stay in KSP space.

The view adapter reflects Z and triangle winding exactly once. This module
does not load Unity code, shaders, animations, physics, or plugin components.
"""
import base64
import math
from pathlib import Path
import struct
from ..files import ManagerError


class Reader:
    def __init__(self,data):
        if len(data)>64*1024**2:raise ManagerError('Model exceeds the 64 MiB limit.')
        self.data=data;self.offset=0;self.vertices=0;self.materials=[];self.textures=[];self.warnings=set();self.nodes=0

    def take(self,count):
        if count<0 or self.offset+count>len(self.data):raise ManagerError('Model data is truncated.')
        result=self.data[self.offset:self.offset+count];self.offset+=count;return result

    def integer(self):return struct.unpack('<i',self.take(4))[0]
    def count(self,limit=100000):
        value=self.integer()
        if not 0<=value<=limit:raise ManagerError('Model element count exceeds its limit.')
        return value
    def floats(self,count):
        result=list(struct.unpack('<'+str(count)+'f',self.take(count*4)))
        if any(not math.isfinite(v) for v in result):raise ManagerError('Model contains non-finite geometry.')
        return result
    def string(self):
        length=0
        for n in range(5):
            b=self.take(1)[0];length|=(b&127)<<(7*n)
            if not b&128:break
        else:raise ManagerError('Invalid model string length.')
        if length>65536:raise ManagerError('Model string exceeds its limit.')
        return self.take(length).decode('utf-8',errors='replace')

    def mesh(self):
        if self.integer()!=13:raise ManagerError('Invalid model mesh header.')
        count=self.count(2000000);self.vertices+=count
        if self.vertices>2000000:raise ManagerError('Model exceeds two million vertices.')
        self.count(10000);mesh={'count':count,'groups':[]}
        while True:
            tag=self.integer()
            if tag==22:break
            if tag in (14,15,16,17,18,20,32):
                size={14:12,15:8,16:8,17:12,18:16,20:32,32:4}[tag];raw=self.take(count*size)
                if tag in (14,15,17):
                    vals=struct.unpack('<'+str(count*size//4)+'f',raw)
                    if any(not math.isfinite(v) for v in vals):raise ManagerError('Model geometry is not finite.')
                    mesh[{14:'positions',15:'uv',17:'normals'}[tag]]=base64.b64encode(raw).decode()
            elif tag==19:
                length=self.count(12000000)
                if length%3:raise ManagerError('Model triangles are incomplete.')
                raw=self.take(length*4)
                if any(i>=count for (i,) in struct.iter_unpack('<I',raw)):raise ManagerError('Model triangle index exceeds vertex count.')
                mesh['groups'].append(base64.b64encode(raw).decode())
            elif tag==21:self.take(self.count(20000)*64)
            else:raise ManagerError('Unsupported mesh record '+str(tag)+'.')
        return mesh

    def texture_property(self):return {'index':self.integer(),'scale':self.floats(2),'offset':self.floats(2)}

    def material(self):
        material={'name':self.string(),'textures':{},'colors':{},'floats':{}}
        if self.version>=4:
            material['shader']=self.string()
            for _ in range(self.count(10000)):
                name=self.string();kind=self.integer()
                if kind in (0,1):material['colors'][name]=self.floats(4)
                elif kind in (2,3):material['floats'][name]=self.floats(1)[0]
                elif kind==4:material['textures'][name]=self.texture_property()
                else:raise ManagerError('Unsupported material property.')
        else:
            kind=self.integer();material['shader']='legacy/'+str(kind)
            layouts={1:'t',2:'tcs',3:'tb',4:'tbcs',5:'tec',6:'tcsec',7:'tbcsec',8:'ts',9:'tbs',10:'t',11:'tscs',12:'tc',13:'tc',14:'tcs',15:'tcs'}
            if kind not in layouts:raise ManagerError('Unsupported legacy material.')
            for token in layouts[kind]:
                if token in 'tbe':material['textures'][{'t':'_MainTex','b':'_BumpMap','e':'_Emissive'}[token]]=self.texture_property()
                elif token=='c':material['colors']['_Color']=self.floats(4)
                else:material['floats']['_Shininess']=self.floats(1)[0]
        return material

    def animation(self):
        for _ in range(self.count(10000)):
            self.string();self.take(24);self.integer()
            for _ in range(self.count(100000)):
                self.string();self.string();kind=self.integer();self.integer();second=self.integer()
                count=second if kind==8 else self.count(1000000)
                if not 0<=count<=1000000:raise ManagerError('Animation key count exceeds its limit.')
                self.take(count*20)
        self.string();self.take(1);self.warnings.add('Animations are shown in their exported rest pose.')

    def node(self,depth=0):
        self.nodes+=1
        if depth>128 or self.nodes>100000:raise ManagerError('Model hierarchy exceeds its limit.')
        node={'name':self.string(),'position':self.floats(3),'rotation':self.floats(4),'scale':self.floats(3),'children':[],'materials':[]}
        if self.version<3:self.take(4) # Legacy transform scale includes a fourth component.
        while self.offset<len(self.data):
            tag=self.integer()
            if tag==1:return node
            if tag==0:node['children'].append(self.node(depth+1))
            elif tag==7:node['mesh']=self.mesh()
            elif tag==8:
                if self.version>0:self.take(2)
                node['materials']=[self.integer() for _ in range(self.count(10000))]
            elif tag==9:
                node['materials']=[self.integer() for _ in range(self.count(10000))]
                self.take(24+4+1)
                for _ in range(self.count(20000)):self.string()
                node['mesh']=self.mesh();self.warnings.add('Skinned meshes are shown in their rest pose.')
            elif tag==10:
                self.materials.extend(self.material() for _ in range(self.count(10000)))
            elif tag==12:
                self.textures.extend({'name':self.string(),'type':self.integer()} for _ in range(self.count(10000)))
            elif tag==24:self.string();self.integer()
            elif tag in (3,25):
                self.take(2 if tag==25 else 1);self.mesh()
            elif tag in (4,26):self.take((1 if tag==26 else 0)+16)
            elif tag in (5,27):self.take((1 if tag==27 else 0)+24)
            elif tag in (6,28):self.take((1 if tag==28 else 0)+24)
            elif tag==29:self.take(76)
            elif tag==2:self.animation()
            elif tag==23:self.take(36 if self.version>1 else 32)
            elif tag==30:self.take(41)
            elif tag==31:
                self.take(1+4+12+8+4+16+1+8+8+8+36+12+2+80+24+4+24+4+2+12+4+12+4)
                self.warnings.add('Particle effects are omitted from static previews.')
            else:raise ManagerError('Unsupported MU record '+str(tag)+' at byte '+str(self.offset-4)+'.')
        if depth:raise ManagerError('Model child transform is not closed.')
        return node


def decode_mu(data):
    reader=Reader(data)
    if reader.integer()!=76543:raise ManagerError('This is not a KSP MU model.')
    reader.version=reader.integer()
    if not 0<=reader.version<=5:raise ManagerError('Unsupported MU model version.')
    name=reader.string();root=reader.node()
    return {'name':name,'version':reader.version,'root':root,'materials':reader.materials,'textures':reader.textures,'warnings':sorted(reader.warnings)}


def model_scene(index,part_id):
    part=index.parts.get(part_id)
    if not part:raise ManagerError('This part is not installed in the selected profile.')
    scenes=[];issues=list(part['issues'])
    for reference in part['models']:
        try:
            file=index.asset(reference['asset'])
            if file.suffix.lower()!='.mu' or file.stat().st_size>64*1024**2:raise ManagerError('Invalid model asset.')
            scene=decode_mu(file.read_bytes())
            for texture in scene['textures']:
                original=texture['name'];override=reference.get('textures',{}).get(original)
                candidates=[]
                if override:candidates.append(index.gamedata/override)
                candidates.extend([file.parent/original,index.gamedata/original])
                texture['asset']=None
                for candidate in candidates:
                    for ext in ('','.dds','.png','.jpg','.jpeg','.tga','.mbm'):
                        try:key=index.asset_id(Path(str(candidate)+ext))
                        except ManagerError:continue
                        if key:texture['asset']=key;texture['format']=index.asset(key).suffix.lower();break
                    if texture['asset']:break
            scene['transform']={k:reference[k] for k in ('position','rotation','scale')};scenes.append(scene)
            issues.extend(scene['warnings'])
        except (OSError,ManagerError) as error:issues.append(str(error))
    return {'part':part_id,'scenes':scenes,'issues':list(dict.fromkeys(issues))}
