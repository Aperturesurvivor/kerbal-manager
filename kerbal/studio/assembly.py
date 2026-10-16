"""Source-preserving assembly operations and KSP-space attachment math."""
import math
import re
import uuid
from .config import ConfigDocument
from .craft import vector, numbers
from ..files import ManagerError


def qmul(a,b):
    x,y,z,w=a;X,Y,Z,W=b
    return [w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z]
def inverse(q):return [-q[0],-q[1],-q[2],q[3]]
def rotate(q,p):return qmul(qmul(q,[*p,0]),inverse(q))[:3]
def plus(a,b):return [x+y for x,y in zip(a,b)]
def minus(a,b):return [x-y for x,y in zip(a,b)]
def multiply(a,b):return [x*y for x,y in zip(a,b)]
def normalize(q):
    length=math.sqrt(sum(x*x for x in q))
    if length<1e-12:raise ManagerError('A direction or rotation cannot be zero.')
    return [x/length for x in q]
def between(a,b):
    a=normalize(a);b=normalize(b);dot=sum(x*y for x,y in zip(a,b))
    cross=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
    if dot < -0.999999:
        axis=[0,-a[2],a[1]] if abs(a[0])<.9 else [-a[2],0,a[0]]
        return [*normalize(axis),0]
    return normalize([*cross,1+dot])


def edit(raw,sets=None,add=None,remove=None):
    doc=ConfigDocument.parse(raw.encode());node=doc.root.children('PART')[0];patches=[]
    for name,value in (sets or {}).items():patches.append(doc.set_value(node,name,value))
    for name,predicate in (remove or {}).items():
        for item in node.values(name):
            if predicate(item.text):
                start=doc.text.rfind('\n',0,item.start)+1;end=doc.text.find('\n',item.end)
                patches.append((start,end+1 if end>=0 else item.end,''))
    if add:
        patches.append((node.close,node.close,''.join('\t'+name+' = '+str(value)+doc.newline for name,value in add)))
    return doc.patch(patches).decode()


def target(value):
    fields=value.split(',');return fields[1].split('_0|')[0] if len(fields)>1 else ''


class Assembly:
    def __init__(self,craft,parts):
        self.craft=craft;self.doc=craft.doc;self.parts=parts
        self.rows={p['id']:p for p in craft.summary()['instances']}
        self.raw={n.get('part'):self.doc.text[n.start:n.end] for n in craft.nodes};self.added=[]

    def branch(self,identifier):
        if identifier not in self.rows:raise ManagerError('Select a craft part first.')
        result=[];todo=[identifier]
        while todo:
            current=todo.pop();result.append(current);todo.extend(reversed(self.rows[current]['children']))
        return result

    def new_id(self,part):
        while True:
            value=part+'_'+str(uuid.uuid4().int&0xffffffff)
            if value not in self.raw:return value

    def update(self,identifier,sets=None,add=None,remove=None):self.raw[identifier]=edit(self.raw[identifier],sets,add,remove)

    def release(self,parent,identifier):
        if not parent:return
        self.update(parent,remove={'link':lambda v:v==identifier,'attN':lambda v:target(v)==identifier or target(v).startswith(identifier+'_')})

    def node(self,identifier,name):
        row=self.rows[identifier];part=self.parts.get(row['part'])
        if not part:raise ManagerError('Attachment data is missing for '+row['part']+'.')
        result=next((n for n in part['nodes'] if n['name']==name),None)
        if not result:raise ManagerError('The selected attachment node is unavailable.')
        return result

    def pose(self,identifier,position,rotation):
        row=self.rows[identifier];old=normalize(row['rotation']);new=normalize(rotation);delta=qmul(new,inverse(old))
        for child in self.branch(identifier):
            current=self.rows[child];p=plus(position,rotate(delta,minus(current['position'],row['position'])));q=qmul(delta,current['rotation'])
            sets={'pos':numbers(p),'rot':numbers(q),'attPos0':numbers(p),'attRot0':numbers(q)}
            self.update(child,sets)

    def connect(self,identifier,parent,command):
        if parent not in self.rows or parent in self.branch(identifier):raise ManagerError('A part cannot attach to itself or its descendants.')
        child=self.rows[identifier];p=self.rows[parent];mode=command.get('mode','stack')
        if mode=='stack':
            pn=command.get('parentNode','top');cn=command.get('childNode','bottom')
            parent_node=self.node(parent,pn);child_node=self.node(identifier,cn)
            parent_raw=ConfigDocument.parse(self.raw[parent].encode()).root.children('PART')[0]
            for value in parent_raw.values('attN'):
                if value.text.split(',')[0]==pn and target(value.text) not in ('Null_0','None','',identifier):raise ManagerError('That attachment node is already occupied.')
            pq=normalize(p['rotation']);rotation=qmul(pq,between(multiply(child_node['direction'],child['mirror']),[-x for x in multiply(parent_node['direction'],p['mirror'])]))
            position=minus(plus(p['position'],rotate(pq,multiply(parent_node['position'],p['mirror']))),rotate(rotation,multiply(child_node['position'],child['mirror'])))
            self.release(child['parent'],identifier)
            self.update(parent,add=[('link',identifier),('attN',pn+','+identifier)],remove={'attN':lambda v:v.split(',')[0]==pn})
            self.update(identifier,{'attm':0},add=[('attN',cn+','+parent)],remove={'attN':lambda v:True,'srfN':lambda v:True})
        elif mode=='surface':
            self.node(identifier,'srfAttach')
            position=vector(command.get('position',plus(p['position'],[1,0,0])),3,None);rotation=vector(command.get('rotation',child['rotation']),4,None)
            self.release(child['parent'],identifier);self.update(parent,add=[('link',identifier)])
            self.update(identifier,{'attm':1},add=[('srfN','srfAttach,'+parent)],remove={'attN':lambda v:True,'srfN':lambda v:True})
        else:raise ManagerError('Choose stack or surface attachment.')
        self.pose(identifier,position,rotation)

    def create(self,command):
        part_id=command.get('part');definition=self.parts.get(part_id)
        if not definition or not definition.get('placementAllowed'):raise ManagerError('This part cannot be placed safely: its definition or static behavior is unsupported.')
        identifier=self.new_id(part_id)
        header={'part':identifier,'partName':'Part','pos':'0,0,0','attPos':'0,0,0','attPos0':'0,0,0','rot':'0,0,0,1','attRot':'0,0,0,1','attRot0':'0,0,0,1','mir':'1,1,1','symMethod':'Radial','autostrutMode':'Off','istg':'0','resPri':'0','dstg':'0','sidx':'0','sqor':'-1','sepI':'0','attm':'0','modCost':'0','modMass':'0','modSize':'0,0,0'}
        raw='PART\n{\n'+''.join('\t'+k+' = '+v+'\n' for k,v in header.items())+definition.get('template','')+'\n\tEVENTS\n\t{\n\t}\n\tACTIONS\n\t{\n\t}\n\tPARTDATA\n\t{\n\t}\n}\n'
        self.raw[identifier]=raw;self.added.append(identifier)
        self.rows[identifier]={'id':identifier,'part':part_id,'position':[0,0,0],'rotation':[0,0,0,1],'mirror':[1,1,1],'parent':None,'children':[]}
        if len(self.rows)>1:
            parent=command.get('parent')
            if not parent:raise ManagerError('Select the parent part before placing another part.')
            self.connect(identifier,parent,command)

    def clone(self,identifier,position_fn,rotation_fn,mirror=False):
        branch=self.branch(identifier);row=self.rows[identifier];parent=row['parent']
        if not parent:raise ManagerError('The root cannot be duplicated as a second assembly. Select a branch.')
        self.node(identifier,'srfAttach')
        mapping={old:self.new_id(self.rows[old]['part']) for old in branch}
        for old,new in mapping.items():
            raw=self.raw[old]
            # Rewrite only graph-bearing PART values, never arbitrary mod text.
            doc=ConfigDocument.parse(raw.encode());node=doc.root.children('PART')[0];patches=[]
            for key in ('part','link','sym','attN','srfN'):
                for value in node.values(key):
                    replacement=value.text
                    for src,dst in sorted(mapping.items(),key=lambda x:-len(x[0])):
                        replacement=re.sub(r'(?<![\w.])'+re.escape(src)+r'(?=$|[, _])',dst,replacement)
                    if replacement!=value.text:patches.append((value.start,value.end,replacement))
            self.raw[new]=doc.patch(patches).decode();self.added.append(new)
            current=self.rows[old]
            sets={'part':new,'pos':numbers(position_fn(current['position'])),'attPos0':numbers(position_fn(current['position'])),'rot':numbers(rotation_fn(current['rotation'])),'attRot0':numbers(rotation_fn(current['rotation']))}
            if mirror:sets['mir']=numbers([-current['mirror'][0],*current['mirror'][1:]])
            self.update(new,sets,remove={'sym':lambda v:True})
        clone=mapping[identifier]
        self.update(clone,{'attm':1},add=[('srfN','srfAttach,'+parent)],remove={'attN':lambda v:True,'srfN':lambda v:True})
        self.update(parent,add=[('link',clone)])
        return mapping

    def run(self,command):
        kind=command['type'];identifier=command.get('id')
        if kind=='add':self.create(command)
        elif kind=='transform':
            row=self.rows.get(identifier)
            if row is None:raise ManagerError('Select a part first.')
            self.pose(identifier,vector(command.get('position',row['position']),3,None),vector(command.get('rotation',row['rotation']),4,None))
        elif kind=='attach':self.connect(identifier,command.get('parent'),command)
        elif kind=='remove':
            branch=set(self.branch(identifier));self.release(self.rows[identifier]['parent'],identifier)
            for old in branch:self.raw[old]=''
            for old in set(self.rows)-branch:
                self.update(old,remove={'sym':lambda v:v in branch,'attN':lambda v:any(target(v)==b or target(v).startswith(b+'_') for b in branch),'srfN':lambda v:any(target(v)==b or target(v).startswith(b+'_') for b in branch)})
        elif kind=='duplicate':
            offset=vector(command.get('offset',[1,0,0]),3,None)
            self.clone(identifier,lambda p:plus(p,offset),lambda q:q)
        elif kind=='symmetry':
            row=self.rows.get(identifier)
            if not row or not row['parent']:raise ManagerError('Select a non-root branch for symmetry.')
            mode=command.get('mode','radial');count=int(command.get('count',2))
            if mode not in ('radial','mirror') or not 2<=count<=8 or (mode=='mirror' and count!=2):raise ManagerError('Choose mirror ×2 or radial ×2–8.')
            if any(ConfigDocument.parse(self.raw[k].encode()).root.children('PART')[0].values('sym') for k in self.branch(identifier)):raise ManagerError('This branch already belongs to a symmetry group.')
            parent=self.rows[row['parent']];pq=normalize(parent['rotation']);origin=parent['position'];groups={old:[old] for old in self.branch(identifier)}
            for n in range(1,count):
                if mode=='radial':
                    angle=math.tau*n/count;delta=qmul(qmul(pq,[0,math.sin(angle/2),0,math.cos(angle/2)]),inverse(pq))
                    pf=lambda p:plus(origin,rotate(delta,minus(p,origin)));qf=lambda q:qmul(delta,q)
                else:
                    def pf(p):
                        local=rotate(inverse(pq),minus(p,origin));local[0]*=-1;return plus(origin,rotate(pq,local))
                    def qf(q):
                        local=qmul(inverse(pq),q);return qmul(pq,[local[0],-local[1],-local[2],local[3]])
                mapping=self.clone(identifier,pf,qf,mode=='mirror')
                for old,new in mapping.items():groups[old].append(new)
            for group in groups.values():
                for part in group:self.update(part,{'symMethod':'Mirror' if mode=='mirror' else 'Radial'},add=[('sym',other) for other in group if other!=part])
        else:raise ManagerError('Unknown assembly operation.')
        edits=[(n.start,n.end,self.raw[n.get('part')]) for n in self.craft.nodes]
        if self.added:edits.append((len(self.doc.text),len(self.doc.text),self.doc.newline+self.doc.newline.join(self.raw[i].replace('\r\n','\n').replace('\n',self.doc.newline) for i in self.added)))
        result=self.doc.patch(edits)
        from .craft import CraftDocument
        errors=CraftDocument(result).validate()
        if errors:raise ManagerError('Assembly edit rejected: '+errors[0])
        return result
