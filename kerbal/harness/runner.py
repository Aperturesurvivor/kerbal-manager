"""Natural completion with compact working context and optional caller budgets."""
from dataclasses import dataclass
import json
import time

from ..files import ManagerError
from .context import build_context, WorkingHistory
from .prompts import PROMPT_VERSION, instructions, finalization
from .tools import ToolRegistry


@dataclass(frozen=True)
class RunLimits:
    rounds:int|None=None
    tool_calls:int|None=None
    seconds:float|None=None
    final_seconds:float=15
    provider_seconds:float=120
    context_chars:int=24000
    working_chars:int=48000


class Runner:
    def __init__(self,engine,request,config,limits=None):
        self.engine,self.request,self.config=engine,request,config
        self.limits=limits or RunLimits();self.tools=ToolRegistry(engine)

    def run(self,identifier,messages,progress,cancelled,request_change,permission):
        profile=self.engine.profile_record(identifier)
        context=build_context(profile,messages,permission,self.limits.context_chars)
        history=WorkingHistory(context.history,self.limits.working_chars);effects=[];candidates={};calls=0;reason=None
        deadline=time.monotonic()+self.limits.seconds if self.limits.seconds is not None else None
        round_index=0
        base=instructions(request_change is not None)+'\nSelected profile data: '+json.dumps(context.profile)

        def emit(phase,label,**data):progress({'phase':phase,'label':label,**data},effects)
        def remaining():return max(0,deadline-time.monotonic()) if deadline is not None else float('inf')
        def references(text):
            try:return self.engine.catalog.references(text,candidates.values(),profile.get('version'))
            except (ManagerError,OSError):return []
        def result(text,partial=False,stopped=False):
            data={'text':text[:12000],'effects':effects,'modReferences':references(text),'stopReason':'cancelled' if stopped else reason or 'complete'}
            if partial:data['partial']=True
            if stopped:data['cancelled']=True
            return data
        def stop():return result('Stopped. Completed actions and proposals are retained.',stopped=True)
        def fallback():
            text='The provider connection stopped after some actions completed.' if reason=='provider_error' else 'I reached the '+('time' if reason=='time_limit' else 'research')+' limit for this request.'
            verified=list(candidates.values())[:6]
            if verified:text+=' Here are the catalog results I verified:\n\n'+'\n'.join('- **'+m['name']+'**'+(' — '+str(m.get('description',''))[:160] if m.get('description') else '') for m in verified)
            text+='\n\nThe request is incomplete. Any proposed changes are retained for review; ask a focused follow-up to continue.'
            return result(text,partial=True)
        def ask(final=False):
            if cancelled():return None
            emit('finalize' if final else 'provider','Summarizing verified results…' if final else 'Waiting for '+self.config['provider']+'…',round=round_index+1,roundLimit=self.limits.rounds)
            payload={'model':self.config['model'],'instructions':base+('\n\n'+finalization() if final else ''),'input':history.input(),'tools':[] if final else self.tools.schemas(),'parallel_tool_calls':False,'store':False,'include':['reasoning.encrypted_content'],'reasoning':{'effort':'low'},'max_output_tokens':3000}
            stages={'connecting':'Connecting to Grok…','authenticating':'Checking the saved Grok session…','preparing':'Preparing the Grok request…','waiting':'Waiting for Grok…'}
            def activity(stage):
                if stage in stages and not final:emit('provider',stages[stage],round=round_index+1,roundLimit=self.limits.rounds)
            timeout=min(self.limits.provider_seconds,remaining() if final else max(.1,remaining()-self.limits.final_seconds))
            response=self.request(payload,timeout,self.config,cancelled,activity=activity)
            if not isinstance(response,dict) or not isinstance(response.get('output',[]),list) or any(not isinstance(item,dict) for item in response.get('output',[])):
                raise ManagerError('The model returned an invalid response.')
            return response.get('output',[])
        def readable(output):
            chunks=[]
            for item in output:
                if item.get('type')!='message':continue
                content=item.get('content',[])
                if not isinstance(content,list):raise ManagerError('The model returned an invalid response.')
                for chunk in content:
                    if not isinstance(chunk,dict):raise ManagerError('The model returned an invalid response.')
                    if chunk.get('type')=='output_text':
                        if not isinstance(chunk.get('text'),str):raise ManagerError('The model returned an invalid response.')
                        chunks.append(chunk['text'])
            return '\n'.join(chunks).strip()

        emit('context','Preparing profile context…',promptVersion=PROMPT_VERSION,messages=len(context.history),contextChars=sum(len(m['content']) for m in context.history),omittedMessages=context.omitted)
        while self.limits.rounds is None or round_index<self.limits.rounds:
            if cancelled():return stop()
            if remaining()<=self.limits.final_seconds:reason='time_limit';break
            try:output=ask()
            except ManagerError:
                if cancelled():return stop()
                if candidates or effects:reason='provider_error';return fallback()
                raise
            if cancelled():return stop()
            functions=[item for item in output if item.get('type')=='function_call']
            if not functions:
                text=readable(output)
                if not text:raise ManagerError('The model returned no readable response. Try a shorter request.')
                return result(text)
            results=[]
            for item in functions:
                if cancelled():return stop()
                name=item.get('name');safe_name=name if isinstance(name,str) else ''
                if (self.limits.tool_calls is not None and calls>=self.limits.tool_calls) or remaining()<=self.limits.final_seconds:
                    reason='tool_limit' if self.limits.tool_calls is not None and calls>=self.limits.tool_calls else 'time_limit'
                    value={'error':'The research budget ended. This tool request was not executed.'}
                else:
                    calls+=1
                    labels={'search_mods':'Searching the catalog…','inspect_mod':'Reading mod details…','installed_mods':'Checking installed mods…','diagnose':'Checking this setup…','queue_mod':'Preparing a change proposal…'}
                    emit('tool',labels.get(safe_name,'Validating a tool request…'),tool=safe_name,step=calls,toolLimit=self.limits.tool_calls)
                    try:
                        args=json.loads(item.get('arguments','{}'))
                        value=self.tools.execute(name,args,profile,effects,request_change)
                    except (ValueError,KeyError,TypeError):value={'error':'Invalid tool arguments.'}
                    except (ManagerError,OSError):value={'error':'This action is unavailable for the selected profile. Review it in Configuration.'}
                    if safe_name in ('search_mods','inspect_mod','installed_mods') and not value.get('error'):
                        for mod in value.get('items',[value] if safe_name=='inspect_mod' else []):
                            if isinstance(mod,dict) and isinstance(mod.get('id'),str):candidates[mod['id']]=mod
                    if value.get('error'):label='Tool request could not complete'
                    elif safe_name=='search_mods':label='Found '+str(value['total'])+' matching mod'+('' if value['total']==1 else 's')
                    elif safe_name=='inspect_mod':label='Read '+str(value.get('name','mod details'))[:150]
                    elif safe_name=='installed_mods':label='Checked installed mods'
                    elif safe_name=='queue_mod':label='Prepared a mod-change proposal'
                    else:label='Setup checks completed'
                    emit('tool_complete',label,tool=safe_name,step=calls,toolLimit=self.limits.tool_calls)
                results.append({'type':'function_call_output','call_id':item.get('call_id',''),'output':json.dumps(value)})
            if history.append(output,results):emit('context','Condensing earlier tool results…',omittedRounds=history.omitted)
            round_index+=1
            if reason:break
        reason=reason or 'tool_limit'
        if cancelled():return stop()
        if remaining()<1:return fallback()
        try:
            output=ask(final=True)
            if cancelled():return stop()
            # Answer-only means no tool may execute, even if a provider ignores it.
            if any(item.get('type')=='function_call' for item in output):return fallback()
            text=readable(output)
            if text:return result(text+'\n\nThis is a partial answer: the request’s research limit was reached.',partial=True)
        except ManagerError:
            if cancelled():return stop()
        return fallback()
