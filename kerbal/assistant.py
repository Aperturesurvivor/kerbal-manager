"""Connection/settings facade for the provider-independent Vector harness.

No shell, arbitrary paths, apply/restore/launch, external URL tools, or key output.
Provider transport is injectable for offline contract tests.
"""
import json
import os
from pathlib import Path
import re
import threading
import tempfile
from urllib.error import HTTPError, URLError
from urllib.request import Request, HTTPRedirectHandler, build_opener
from .files import ManagerError
from .providers import PROVIDERS, custom_endpoint, encode, decode
from .grok import GrokSubscription

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl): return None

# Never forward a user API key through an endpoint redirect.
urlopen = build_opener(NoRedirect()).open

from .harness.context import validate_messages
from .harness.prompts import instructions
from .harness.tools import TOOLS, ToolRegistry
from .harness.runner import Runner

# Compatibility for existing integrations; prompt sources live in harness/prompts.
INSTRUCTIONS=instructions(False)


class Assistant:
    def __init__(self, engine, transport=None, limits=None):
        self.engine=engine;self.transport=transport;self.limits=limits;self.lock=threading.Lock()
        self.grok=GrokSubscription(engine)

    def saved_values(self):
        file=self.engine.home/'assistant.env'
        allowed={'ASSISTANT_PROVIDER','CUSTOM_BASE_URL'}|{prefix+suffix for _,_,_,prefix,_ in PROVIDERS.values() for suffix in ('_API_KEY','_MODEL')}
        try: lines=file.read_text().splitlines() if file.is_file() and not file.is_symlink() else []
        except (OSError,UnicodeError): lines=[]
        values={}
        for line in lines:
            key,sep,value=line.partition('=')
            if sep and key.strip() in allowed: values[key.strip()]=value.strip().strip('"\'')
        return values

    def configuration(self, provider=None, values=None):
        values=self.saved_values() if values is None else values
        provider=provider or values.get('ASSISTANT_PROVIDER') or os.environ.get('ASSISTANT_PROVIDER','openai')
        if provider not in PROVIDERS: provider='openai'
        name,url,protocol,prefix,default=PROVIDERS[provider]
        saved=values.get(prefix+'_API_KEY','')
        key=saved or os.environ.get(prefix+'_API_KEY','')
        model=values.get(prefix+'_MODEL') or os.environ.get(prefix+'_MODEL') or default
        if model and not re.fullmatch(r'[A-Za-z0-9_.:/-]{1,120}',model): model=default
        local=False;base=''
        if provider=='custom':
            base=values.get('CUSTOM_BASE_URL') or os.environ.get('CUSTOM_BASE_URL','')
            try:
                url,local=custom_endpoint(base)
                base=url[:-len('/chat/completions')]
            except ManagerError: key='';url='';base=''
        if protocol=='subscription':key=''
        return {'key':key,'model':model,'providerId':provider,'provider':name,'url':url,'protocol':protocol,'local':local,'baseUrl':base,'keySource':'subscription' if protocol=='subscription' else 'saved' if saved else 'environment' if key else 'none'}

    def status(self):
        values=self.saved_values();config=self.configuration(values=values);grok=self.grok.status()
        connections={}
        for identifier in PROVIDERS:
            item=self.configuration(identifier,values)
            connections[identifier]={k:item[k] for k in ('model','keySource','baseUrl')}
            connections[identifier]['configured']=bool(item['model'] and (grok['status']=='connected' and grok['available'] if item['protocol']=='subscription' else item['key'] or item['local']))
        return {k:config[k] for k in ('model','providerId','provider','keySource','baseUrl')}|{'saved':bool(values),'configured':bool(connections[config['providerId']]['configured'] or self.transport),'connections':connections,'grok':grok,'providers':[{'id':identifier,'name':item[0],'defaultModel':item[4]} for identifier,item in PROVIDERS.items()]}

    def save_configuration(self,data):
        if not self.lock.acquire(blocking=False):raise ManagerError('Wait for the assistant request to finish before changing its connection.')
        temporary=None
        try:
            target=self.engine.home/'assistant.env'
            if target.is_symlink() or (target.exists() and (not target.is_file() or target.stat().st_nlink!=1)):
                raise ManagerError('The connection file must be a regular private file.')
            if data.get('remove') is True:
                if set(data)!={'remove'}:raise ManagerError('Invalid connection settings.')
                target.unlink(missing_ok=True)
                return self.status()
            if set(data) not in ({'provider','model','key'}, {'provider','model','key','baseUrl'}):raise ManagerError('Invalid connection settings.')
            if 'baseUrl' in data and data.get('provider')!='custom':raise ManagerError('Only custom connections accept a base URL.')
            provider=data['provider'];model=data['model'];key=data['key']
            if not isinstance(provider,str) or provider not in PROVIDERS:raise ManagerError('Choose a supported provider.')
            if not isinstance(model,str) or not re.fullmatch(r'[A-Za-z0-9_.:/-]{1,120}',model):raise ManagerError('Enter a valid model ID.')
            if provider=='openrouter' and '/' not in model:raise ManagerError('OpenRouter model IDs include the provider, for example openai/gpt-6-luna.')
            if not isinstance(key,str):raise ManagerError('Enter a valid API key.')
            subscription=provider=='grok-subscription'
            if subscription:
                status=self.grok.status()
                if key:raise ManagerError('Grok subscriptions use browser sign-in, not an API key.')
                if status['status']!='connected' or not status['available']:raise ManagerError('Connect your Grok subscription before saving.')
                if model not in status.get('models',[]):raise ManagerError('Choose a model offered by the connected Grok client.')
            current=self.configuration(provider);local=False;base=''
            if provider=='custom':
                endpoint,local=custom_endpoint(data.get('baseUrl',current['baseUrl']))
                base=endpoint[:-len('/chat/completions')]
            if not subscription and not key and (provider!='custom' or base==current['baseUrl']):key=current['key']
            if not subscription and not (local and not key) and not re.fullmatch(r'[A-Za-z0-9._~+\-]{16,4096}',key):raise ManagerError('Enter an API key without spaces or line breaks.')
            prefix=PROVIDERS[provider][3]
            values=self.saved_values()
            values.update(ASSISTANT_PROVIDER=provider,**{prefix+'_MODEL':model})
            if not subscription:values[prefix+'_API_KEY']=key
            else:values.pop(prefix+'_API_KEY',None)
            if provider=='custom':values['CUSTOM_BASE_URL']=base
            with tempfile.NamedTemporaryFile(mode='w',dir=self.engine.home,prefix='.assistant-',delete=False) as file:
                temporary=Path(file.name);os.fchmod(file.fileno(),0o600)
                file.write(''.join(name+'='+value+'\n' for name,value in sorted(values.items())))
                file.flush();os.fsync(file.fileno())
            os.replace(temporary,target);temporary=None
            return self.status()
        except OSError:
            raise ManagerError('The connection could not be saved. Check access to the manager’s private data folder.') from None
        finally:
            if temporary is not None:temporary.unlink(missing_ok=True)
            self.lock.release()

    def request(self,payload,timeout,config=None,cancelled=lambda:False,activity=lambda stage:None):
        if self.transport:return self.transport(payload)
        config=config or self.configuration();name=config['provider']
        if config.get('protocol')=='subscription':return self.grok.request(payload,timeout,cancelled,activity=activity)
        if not config['key'] and not config.get('local'):raise ManagerError('Add an API key in Settings → AI connection.')
        protocol=config.get('protocol','responses')
        headers={'Content-Type':'application/json'}
        if config['key']:headers['Authorization']='Bearer '+config['key']
        if protocol=='anthropic':
            headers.pop('Authorization',None);headers.update({'x-api-key':config['key'],'anthropic-version':'2023-06-01'})
        request=Request(config['url'],data=json.dumps(encode(payload,protocol)).encode(),headers=headers,method='POST')
        try:
            with urlopen(request,timeout=timeout) as response:
                data=response.read(2*1024**2+1)
            if len(data)>2*1024**2:raise ManagerError('The model response exceeded the size limit.')
            return decode(json.loads(data),protocol)
        except HTTPError as error:
            code=error.code;error.close()
            raise ManagerError(f'{name} request failed (HTTP {code}). Check the key, model access, and account billing.') from None
        except (URLError,TimeoutError,OSError,ValueError):
            raise ManagerError(f'{name} could not be reached or returned an invalid response. Try again.') from None

    validate_messages=staticmethod(validate_messages)
    mod_summary=staticmethod(ToolRegistry.mod_summary)

    def execute(self,name,args,profile,effects,request_change=None):
        return ToolRegistry(self.engine).execute(name,args,profile,effects,request_change)

    def run(self,identifier,messages,progress=lambda event,effects:None,cancelled=lambda:False,request_change=None,permission=None):
        if not self.status()['configured']:raise ManagerError('Connect an AI provider in Settings → AI connection.')
        if not self.lock.acquire(blocking=False):raise ManagerError('Another assistant request is still running.')
        try:return Runner(self.engine,self.request,self.configuration(),self.limits).run(identifier,messages,progress,cancelled,request_change,permission)
        finally:self.lock.release()
