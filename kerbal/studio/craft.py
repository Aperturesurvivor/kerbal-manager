"""Craft graphs and bounded commands; unknown data stays in source spans."""
import math
import re
from .config import ConfigDocument
from ..files import ManagerError


def vector(value, size, default):
    try:
        result = [float(x) for x in value.split(',')] if isinstance(value,str) else list(value)
        if len(result)!=size or any(not math.isfinite(float(x)) or abs(float(x))>1e9 for x in result): raise ValueError()
        return [float(x) for x in result]
    except (TypeError,ValueError,AttributeError):
        if default is None: raise ManagerError('Invalid or non-finite craft transform.')
        return list(default)


def numbers(value): return ','.join(format(float(x),'.9g') for x in value)


class CraftDocument:
    def __init__(self,data):
        self.doc=ConfigDocument.parse(data); self.root=self.doc.root
        self.nodes=self.root.children('PART')
        if len(self.nodes)>10000: raise ManagerError('Craft exceeds the 10,000 part limit.')

    def to_bytes(self): return self.doc.to_bytes()

    def summary(self):
        instances=[]; issues=[]; parents={}
        for node in self.nodes:
            identifier=node.get('part','')
            match=re.match(r'^(.*)_([0-9]+)$',identifier)
            part=match[1] if match else identifier
            children=[v.text for v in node.values('link')]
            for child in children:
                if child in parents: issues.append('A part has multiple parent links: '+child)
                parents[child]=identifier
            try:
                position=vector(node.get('pos','0,0,0'),3,None)
                rotation=vector(node.get('rot','0,0,0,1'),4,None)
                mirror=vector(node.get('mir','1,1,1'),3,None)
                if sum(x*x for x in rotation)<1e-12: raise ManagerError('Zero rotation quaternion.')
            except ManagerError as error:
                issues.append(str(error));position=[0,0,0];rotation=[0,0,0,1];mirror=[1,1,1]
            try:stage=int(node.get('istg','0'))
            except ValueError:stage=0;issues.append('Invalid stage for '+identifier)
            resources=[]
            for r in node.children('RESOURCE'):
                try: amount=float(r.get('amount','0'));maximum=float(r.get('maxAmount','0'))
                except ValueError: amount=maximum=0;issues.append('Invalid resource quantity.')
                if not math.isfinite(amount) or not math.isfinite(maximum):issues.append('Invalid resource quantity.')
                resources.append({'name':r.get('name',''),'amount':amount if math.isfinite(amount) else 0,'maxAmount':maximum if math.isfinite(maximum) else 0})
            instances.append({'id':identifier,'part':part,'position':position,'rotation':rotation,'mirror':mirror,'parent':None,'children':children,'stage':stage,'resources':resources,'modules':[m.get('name','') for m in node.children('MODULE')]})
        ids=[p['id'] for p in instances];known=set(ids)
        if len(known)!=len(ids):issues.append('Craft has duplicate part instance IDs.')
        if any(not re.fullmatch(r'.+_[0-9]+',p) for p in ids):issues.append('Craft has an invalid part instance ID.')
        for p in instances:
            p['parent']=parents.get(p['id'])
            if any(c not in known for c in p['children']):issues.append('Craft has a missing child reference.')
        by_id={p['id']:p for p in instances}
        for p in instances:
            seen=set();current=p
            while current and current['parent']:
                if current['id'] in seen:issues.append('Craft contains a parent cycle.');break
                seen.add(current['id']);current=by_id.get(current['parent'])
        if instances and sum(p['parent'] is None for p in instances)!=1:issues.append('Craft must have one assembly root.')
        for node in self.nodes:
            for key in ('attN','srfN'):
                for v in node.values(key):
                    fields=v.text.split(',');target=fields[1].strip() if len(fields)>1 else ''
                    if target not in known|{'None','-1','','Null_0'} and not target.startswith('Null_0_') and not any(target.startswith(k+'_') for k in known):issues.append('Craft has a missing attachment reference.')
            for v in node.values('sym'):
                if v.text not in known|{'None','-1',''}:issues.append('Craft has a missing symmetry reference.')
            for entry in node.children():
                if entry.name not in {'MODULE','RESOURCE','EVENTS','ACTIONS','PARTDATA','VESSELNAMING'}:issues.append('Unknown part relationship node: '+entry.name)
        issues=list(dict.fromkeys(issues))
        return {'name':self.root.get('ship','Untitled'),'description':self.root.get('description',''),'facility':self.root.get('type','VAB'),'instances':instances,'issues':issues,'preservationOnly':bool(issues)}

    def validate(self): return self.summary()['issues']

    def apply(self,command,parts):
        kind=command.get('type');summary=self.summary()
        if summary['preservationOnly']: raise ManagerError('This craft is preservation-only: '+summary['issues'][0])
        if kind in {'add','attach','transform','duplicate','remove','symmetry'}:
            from .assembly import Assembly
            return Assembly(self,parts).run(command)
        if kind=='rename':
            name=str(command.get('name','')).strip()
            if not name or len(name)>120:raise ManagerError('Choose a ship name of 1–120 characters.')
            return self.doc.patch([self.doc.set_value(self.root,'ship',name)])
        node=next((n for n in self.nodes if n.get('part')==command.get('id')),None)
        if node is None:raise ManagerError('Select a craft part first.')
        edits=[]
        if kind=='transform':
            if 'position' in command:edits.append(self.doc.set_value(node,'pos',numbers(vector(command['position'],3,None))))
            if 'rotation' in command:
                q=vector(command['rotation'],4,None);length=math.sqrt(sum(x*x for x in q))
                if length<1e-9:raise ManagerError('Rotation cannot be zero.')
                edits.append(self.doc.set_value(node,'rot',numbers([x/length for x in q])))
        elif kind=='stage':
            stage=int(command['stage'])
            if not 0<=stage<=100:raise ManagerError('Stage must be between 0 and 100.')
            edits.append(self.doc.set_value(node,'istg',stage))
        elif kind=='resource':
            resource=next((r for r in node.children('RESOURCE') if r.get('name')==command.get('name')),None)
            if resource is None:raise ManagerError('That resource is not present on this part.')
            amount=float(command['amount']);maximum=float(resource.get('maxAmount','0'))
            if not math.isfinite(amount) or not 0<=amount<=maximum:raise ManagerError('Resource amount is outside the part capacity.')
            edits.append(self.doc.set_value(resource,'amount',format(amount,'.9g')))
        elif kind=='setting':
            allowed={'ModuleEngines':{'thrustPercentage'},'ModuleEnginesFX':{'thrustPercentage'},'ModuleReactionWheel':{'authorityLimiter'}}
            module=next((m for m in node.children('MODULE') if m.get('name')==command.get('module')),None)
            field=command.get('field')
            if module is None or field not in allowed.get(command.get('module'),set()):raise ManagerError('This mod setting is not supported for editing.')
            value=float(command['value'])
            if not math.isfinite(value) or not 0<=value<=100:raise ManagerError('Setting must be between 0 and 100.')
            edits.append(self.doc.set_value(module,field,format(value,'.9g')))
        else:raise ManagerError('Unknown Studio command.')
        result=self.doc.patch(edits)
        if CraftDocument(result).validate():raise ManagerError('The edit would invalidate this craft.')
        return result
