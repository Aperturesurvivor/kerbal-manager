"""Observable contracts of Vector's profile-bound orchestration loop."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from kerbal.assistant import Assistant
from kerbal.engine import Engine
from kerbal.files import ManagerError
from kerbal.harness.runner import RunLimits
from test_manager import game, metadata


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.engine=Engine(home=self.root/'manager',catalog_file=metadata(self.root),discover=False)
        self.profile=self.engine.register(game(self.root/'source'))
        self.payloads=[]

    def tearDown(self):self.temp.cleanup()

    @staticmethod
    def text(text):
        return {'output':[{'type':'message','content':[{'type':'output_text','text':text}]}]}

    @staticmethod
    def call(name,args,identifier):
        return {'output':[{'type':'function_call','name':name,'arguments':json.dumps(args),'call_id':identifier}]}

    def assistant(self,responses,limits=RunLimits(rounds=6,tool_calls=8,seconds=100)):
        def transport(payload):
            self.payloads.append(payload)
            response=responses.pop(0)
            if isinstance(response,Exception):raise response
            return response
        return Assistant(self.engine,transport=transport,limits=limits)

    def research(self):
        return [self.call('search_mods',{'query':'Waterfall','category':'All mods'},'search')]+[
            self.call('inspect_mod',{'id':'Waterfall'},'inspect-'+str(i)) for i in range(5)]

    def test_default_agent_can_finish_naturally_after_many_tool_rounds(self):
        responses=[self.call('inspect_mod',{'id':'Waterfall'},'step-'+str(i)) for i in range(20)]+[self.text('Completed all requested research.')]
        assistant=self.assistant(responses,limits=None)
        result=assistant.run(self.profile['id'],[{'role':'user','text':'Research this setup thoroughly'}])
        self.assertEqual(result['text'],'Completed all requested research.')
        self.assertNotIn('partial',result)
        self.assertEqual(len(self.payloads),21)
        self.assertEqual(result['stopReason'],'complete')

    def test_long_runs_compact_whole_tool_rounds_without_breaking_call_pairs(self):
        responses=[self.call('inspect_mod',{'id':'Waterfall'},'step-'+str(i)) for i in range(30)]+[self.text('Research complete.')]
        assistant=self.assistant(responses,limits=RunLimits(working_chars=4000))
        result=assistant.run(self.profile['id'],[{'role':'user','text':'Keep researching until the task is complete'}])
        last=self.payloads[-1]['input']
        self.assertEqual(result['text'],'Research complete.')
        self.assertIn('Earlier verified tool evidence',json.dumps(last))
        calls={item['call_id'] for item in last if item.get('type')=='function_call'}
        outputs={item['call_id'] for item in last if item.get('type')=='function_call_output'}
        self.assertEqual(calls,outputs)
        self.assertLess(len(calls),30)
        self.assertEqual(last[0]['content'],'Keep researching until the task is complete')

    def test_natural_run_has_no_total_time_limit_and_stop_still_wins(self):
        clock=[0];events=[]
        def transport(payload):
            self.payloads.append(payload);clock[0]+=80
            return self.call('inspect_mod',{'id':'Waterfall'},str(clock[0]))
        assistant=Assistant(self.engine,transport=transport)
        with patch('kerbal.harness.runner.time.monotonic',side_effect=lambda:clock[0]):
            result=assistant.run(self.profile['id'],[{'role':'user','text':'Research thoroughly'}],cancelled=lambda:len(self.payloads)>=4,progress=lambda event,effects:events.append(event))
        self.assertTrue(result['cancelled'])
        self.assertEqual(len(self.payloads),4)
        self.assertGreater(clock[0],100)
        self.assertEqual(len([e for e in events if e.get('phase')=='tool_complete']),3)

    def test_compaction_keeps_provider_signatures_with_their_tool_results(self):
        from kerbal.harness.context import WorkingHistory
        history=WorkingHistory([{'role':'user','content':'Initial request'}],max_chars=100)
        for number in range(3):
            call=self.call('installed_mods',{},str(number))['output']
            call.insert(0,{'type':'provider_message','message':{'role':'assistant','reasoning_content':'signature-'+str(number),'tool_calls':[{'id':str(number)}]}})
            history.append(call,[{'type':'function_call_output','call_id':str(number),'output':'{}'}])
        sent=history.input()
        self.assertEqual([x['call_id'] for x in sent if x.get('type')=='function_call'],['2'])
        self.assertIn('signature-2',json.dumps(sent));self.assertNotIn('signature-0',json.dumps(sent))
        self.assertNotIn('reasoning_content',sent[1]['content'])

    def test_research_budget_reserves_a_tool_free_answer_with_verified_cards(self):
        assistant=self.assistant(self.research()+[self.text('Use **Waterfall Core** for engine plumes.')])
        result=assistant.run(self.profile['id'],[{'role':'user','text':'Build a visual modpack'}])
        self.assertIn('engine plumes',result['text'])
        self.assertEqual(len(self.payloads),7)
        self.assertEqual(self.payloads[-1]['tools'],[])
        self.assertEqual(result['modReferences'],[{'id':'Waterfall','version':'0.11.0'}])
        self.assertEqual(result['stopReason'],'tool_limit')

    def test_finalization_never_executes_a_tool_and_keeps_partial_results(self):
        assistant=self.assistant(self.research()+[self.call('queue_mod',{'id':'Waterfall','action':'install','version':None},'forbidden-final')])
        result=assistant.run(self.profile['id'],[{'role':'user','text':'Find visual mods'}])
        self.assertTrue(result['partial'])
        self.assertIn('Waterfall Core',result['text'])
        self.assertEqual(self.engine.queue(self.profile['id']),[])
        self.assertEqual(self.engine.store.all('job'),[])

    def test_provider_failure_during_finalization_retains_catalog_evidence(self):
        assistant=self.assistant(self.research()+[ManagerError('fixture provider failure')])
        result=assistant.run(self.profile['id'],[{'role':'user','text':'Find visual mods'}])
        self.assertTrue(result['partial'])
        self.assertIn('Waterfall Core',result['text'])
        self.assertEqual(result['modReferences'],[{'id':'Waterfall','version':'0.11.0'}])

    def test_context_keeps_latest_user_message_inside_a_total_character_budget(self):
        assistant=self.assistant([self.text('Ready.')])
        messages=[{'role':'assistant' if i%2==0 else 'user','text':str(i)+'x'*3998} for i in range(16)]
        messages[-1]['text']='Most recent user request'
        assistant.run(self.profile['id'],messages)
        sent=self.payloads[0]['input']
        self.assertLessEqual(sum(len(item['content']) for item in sent),24000)
        self.assertEqual(sent[-1]['content'],'Most recent user request')

    def test_activity_reports_real_steps_without_provider_reasoning(self):
        response=self.text('Use **Waterfall Core**.');response['output'].insert(0,{'type':'reasoning','summary':[{'text':'private-thought-marker'}]})
        assistant=self.assistant([self.call('search_mods',{'query':'Waterfall','category':'All mods'},'lookup'),response])
        events=[]
        assistant.run(self.profile['id'],[{'role':'user','text':'Find Waterfall'}],progress=lambda event,effects:events.append(event))
        self.assertTrue(any(e.get('phase')=='provider' for e in events))
        self.assertTrue(any(e.get('phase')=='tool' and e.get('tool')=='search_mods' for e in events))
        self.assertTrue(any(e.get('phase')=='tool_complete' and 'Found' in e['label'] for e in events))
        self.assertNotIn('private-thought-marker',json.dumps(events))

    def test_malformed_tool_name_is_rejected_without_worker_failure(self):
        assistant=self.assistant([self.call(['shell'],{},'invalid'),self.text('That request was rejected.')])
        result=assistant.run(self.profile['id'],[{'role':'user','text':'Inspect this setup'}])
        self.assertIn('rejected',result['text'])
        self.assertEqual(self.engine.store.all('job'),[])

    def test_batch_tool_limit_pairs_unexecuted_requests_without_running_them(self):
        batch={'output':[self.call('installed_mods',{},str(i))['output'][0] for i in range(20)]}
        assistant=self.assistant([batch,self.text('Only the bounded inspection was completed.')])
        events=[];result=assistant.run(self.profile['id'],[{'role':'user','text':'Inspect this setup'}],progress=lambda event,effects:events.append(event))
        self.assertEqual(len([e for e in events if e.get('phase')=='tool']),8)
        outputs=[i for i in self.payloads[-1]['input'] if i.get('type')=='function_call_output']
        self.assertEqual(len(outputs),20)
        self.assertEqual(len([i for i in outputs if 'not executed' in i['output']]),12)
        self.assertTrue(result['partial'])

    def test_time_budget_reserves_finalization_and_does_not_execute_a_late_tool(self):
        from kerbal.harness.runner import Runner
        clock=[0];calls=[]
        def transport(payload,timeout,config,cancelled,activity):
            calls.append(payload)
            if len(calls)==1:
                clock[0]=70;return self.call('search_mods',{'query':'Waterfall','category':'All mods'},'search')
            if len(calls)==2:
                clock[0]=86;return self.call('queue_mod',{'id':'Waterfall','action':'install','version':None},'late')
            return self.text('I verified **Waterfall Core**; installation was not proposed.')
        with patch('kerbal.harness.runner.time.monotonic',side_effect=lambda:clock[0]):
            result=Runner(self.engine,transport,{'provider':'Fixture','model':'fixture'},RunLimits(rounds=6,tool_calls=8,seconds=100)).run(self.profile['id'],[{'role':'user','text':'Find Waterfall'}],lambda e,f:None,lambda:False,None,None)
        self.assertEqual(calls[-1]['tools'],[])
        self.assertEqual(result['stopReason'],'time_limit')
        self.assertEqual(self.engine.queue(self.profile['id']),[])


if __name__=='__main__':unittest.main()
