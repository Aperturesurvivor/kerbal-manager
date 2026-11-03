"""One registry for model schemas, argument validation and Vector operations."""
from copy import deepcopy

CATEGORIES=['All mods','Visuals','Parts','Gameplay','Utilities']

def tool(name, description, properties):
    return {'type':'function','name':name,'description':description,'strict':True,
            'parameters':{'type':'object','properties':properties,'required':list(properties),'additionalProperties':False}}

TOOLS=[
    tool('search_mods','Search the real catalog without changing the user’s page.',{'query':{'type':'string'},'category':{'type':'string','enum':CATEGORIES}}),
    tool('inspect_mod','Read a catalog mod release and its requirements.',{'id':{'type':'string'}}),
    tool('installed_mods','Read this profile’s CKAN-managed installed mods.',{}),
    tool('diagnose','Run read-only checks; only a summary is sent to the model.',{}),
    tool('queue_mod','Propose an explicitly requested install/removal. The host validates and handles permissions; this tool does not install files.',{'id':{'type':'string'},'action':{'type':'string','enum':['install','remove']},'version':{'type':['string','null']}}),
]
class ToolRegistry:
    def __init__(self,engine):self.engine=engine

    @staticmethod
    def schemas():return deepcopy(TOOLS)

    @staticmethod
    def mcp_schemas():
        definitions=[]
        for tool in ToolRegistry.schemas():
            schema=tool['parameters']
            schema['properties']['profile']={'type':'string','description':'Explicit Vector profile identifier.'}
            schema['required'].append('profile')
            proposal=tool['name']=='queue_mod'
            if proposal:
                schema['properties']['requestId']={'type':'string','description':'Stable unique identifier for this proposal; reuse only with identical arguments.'}
                schema['required'].append('requestId')
            definitions.append({'name':'vector_'+tool['name'],'description':tool['description']+(' Requires approval in Vector; cannot apply files.' if proposal else ''),'inputSchema':schema,'annotations':{'readOnlyHint':not proposal,'destructiveHint':False,'openWorldHint':False,'idempotentHint':True}})
        return definitions

    def external(self,name,args,profile_id,actions,request_id=None):
        actions.identifier(profile_id)
        profile=self.engine.profile_record(profile_id)
        def propose(arguments):
            request={'id':arguments['id'],'type':arguments['action']}
            if arguments['action']=='install' and arguments['version'] is not None:request['version']=arguments['version']
            action=actions.begin_external(profile_id,[request],request_id)
            return {'action':action,'gameFilesChanged':False,'requiresApproval':True}
        return self.execute(name,args,profile,[],request_change=propose)

    @staticmethod
    def mod_summary(mod):
        result={k:mod.get(k) for k in ('id','name','version','description','compatible','category','size')}
        for key,limit in (('id',200),('name',200),('version',120),('description',500),('category',80)):
            if isinstance(result[key],str):result[key]=result[key][:limit]
        return result

    def execute(self,name,args,profile,effects,request_change=None):
        definition=next((t for t in TOOLS if isinstance(name,str) and t['name']==name),None)
        if not definition:return {'error':'That tool is not available. Use the normal review UI.'}
        if not isinstance(args,dict) or set(args)!=set(definition['parameters']['properties']):return {'error':'Invalid tool arguments.'}
        for key,schema in definition['parameters']['properties'].items():
            value=args[key]
            if value is None and isinstance(schema['type'],list) and 'null' in schema['type']:continue
            if not isinstance(value,str) or len(value)>200 or ('enum' in schema and value not in schema['enum']):return {'error':'Invalid tool arguments.'}
        identifier=profile['id']
        # Re-read before each action: archived or reconfigured profiles cannot be used via stale context.
        current=self.engine.profile_record(identifier)
        if current.get('path')!=profile.get('path') or current.get('version')!=profile.get('version'):return {'error':'The profile configuration changed. Ask again from the updated profile.'}
        if name=='search_mods':
            result=self.engine.catalog.search(profile.get('version'),query=args['query'],selected=args['category'],only_compatible=bool(profile.get('version')),limit=12)
            return {'total':result['total'],'items':[self.mod_summary(m) for m in result['items']]}
        if name=='inspect_mod':
            result=self.engine.catalog.detail(args['id'],profile.get('version'))
            return {**self.mod_summary(result),'detail':str(result.get('detail',''))[:3000],'depends':result.get('depends',[])[:20]}
        if name=='installed_mods':
            if profile.get('draft'):return {'items':[],'needsConfiguration':True}
            return {'items':[self.mod_summary(m) for m in self.engine.inventory(self.engine.profile(identifier))['managed']][:80]}
        if name=='diagnose':
            result=self.engine.diagnose(identifier);effects.append({'type':'diagnose','result':result})
            return {'checks':[{k:c.get(k) for k in ('name','status','description')} for c in result.get('checks',[])]}
        if name=='queue_mod':
            if request_change is not None:
                proposed=request_change(args)
                effects.append({'type':'proposal'})
                return proposed
            old=self.engine.queue(identifier)
            if any(q['type']!=args['action'] for q in old):return {'error':'Review installations and removals separately. Open the existing queue first.'}
            if not any(q['id']==args['id'] for q in old):
                request={'id':args['id'],'type':args['action']}
                if args['action']=='install' and args['version'] is not None:request['version']=args['version']
                old=self.engine.queue(identifier,[*old,request],expected=old)
            effects.append({'type':'queue'});return {'queued':old,'gameFilesChanged':False,'requiresHumanReviewAndApply':True}
