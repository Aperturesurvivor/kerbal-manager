"""Durability, replay and cancellation at the real local run boundary."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from kerbal.assistant import Assistant
from kerbal.engine import Engine
from kerbal.files import ManagerError
from test_manager import game, metadata


class ConversationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.environment=patch.dict('os.environ',{'OPENAI_API_KEY':'fixture-only-key','ASSISTANT_PROVIDER':'openai'})
        self.environment.start()
        from test_permissions import FixtureCKAN
        self.ckan=FixtureCKAN()
        self.space=patch('kerbal.files.shutil.disk_usage',return_value=type('Usage',(),{'free':20*1024**3})());self.space.start()
        self.engine=Engine(home=self.root/'state',catalog_file=metadata(self.root),ckan=self.ckan,discover=False);self.ckan.catalog=self.engine.catalog
        folder=game(self.engine.home/'profiles/one')
        self.profile={'id':'one','name':'One','path':str(folder),'version':'1.12.5','managed':True}
        self.engine.store.put('profile','one',self.profile)
        self.entered=threading.Event();self.release=threading.Event();self.release.set()
        self.payloads=[];self.responses=[self.text('A saved answer.')]
        from kerbal.conversations import Conversations
        self.Conversations=Conversations
        self.service=Conversations(self.engine,Assistant(self.engine,transport=self.transport))

    def tearDown(self):
        self.release.set()
        deadline=time.monotonic()+4
        while any(r['status'] in ('queued','running','stopping') for r in self.engine.store.all('assistant-run')) and time.monotonic()<deadline:
            time.sleep(.01)
        if hasattr(self.service,'actions'):
            for worker in list(self.service.actions.workers):worker.join(5)
        self.space.stop();self.environment.stop();self.temp.cleanup()

    @staticmethod
    def text(value):
        return {'output':[{'type':'message','content':[{'type':'output_text','text':value}]}]}

    def transport(self,payload):
        self.payloads.append(payload);self.entered.set();self.release.wait(3)
        response=self.responses.pop(0)
        if isinstance(response,Exception):raise response
        return response

    def wait(self,run):
        deadline=time.monotonic()+4
        while time.monotonic()<deadline:
            run=self.service.get(run['id'])
            if run['status'] not in ('queued','running','stopping'):return run
            time.sleep(.01)
        self.fail('Assistant run did not finish')

    def test_mod_cards_survive_reload_without_storing_images_or_enriching_user_text(self):
        self.responses=[{'output':[{'type':'function_call','name':'search_mods','arguments':json.dumps({'query':'Waterfall','category':'All mods'}),'call_id':'ref-one'}]},self.text('Try **Waterfall Core**.')]
        self.wait(self.service.start('one','Recommend a mod','request-reference-001'))
        stored=self.engine.store.get('conversation','one')
        self.assertEqual(stored['messages'][-1]['modReferences'],[{'id':'Waterfall','version':'0.11.0'}])
        self.assertNotIn('mods',stored['messages'][-1])
        again=self.Conversations(self.engine,Assistant(self.engine,transport=self.transport))
        thread=again.thread('one')
        self.assertEqual(thread['messages'][-1]['mods'][0]['id'],'Waterfall')
        self.assertNotIn('mods',thread['messages'][0])
        self.assertEqual(self.engine.store.get('conversation','one'),stored)
        self.assertEqual(self.engine.store.all('chat-action'),[])

    def test_legacy_bold_references_enrich_read_only_and_missing_catalog_keeps_chat_readable(self):
        saved={'messages':[{'id':'old','role':'assistant','text':'Try **Waterfall Core** and **Made Up Mod**.'}]}
        self.engine.store.put('conversation','one',saved)
        self.assertEqual([m['id'] for m in self.service.thread('one')['messages'][0]['mods']],['Waterfall'])
        self.assertEqual(self.engine.store.get('conversation','one'),saved)
        self.engine.catalog.file.unlink()
        self.assertEqual(self.service.thread('one')['messages'][0]['mods'],[])
        self.assertEqual(self.service.thread('one')['messages'][0]['text'],saved['messages'][0]['text'])

    def test_partial_research_retains_real_mod_cards_after_reload(self):
        self.responses=[{'output':[{'type':'function_call','name':'inspect_mod','arguments':'{"id":"Waterfall"}','call_id':'read-'+str(i)}]} for i in range(6)]+[ManagerError('provider unavailable')]
        run=self.wait(self.service.start('one','Find visual mods','request-partial-cards-001'))
        self.assertEqual(run['status'],'partial')
        self.assertEqual(run['stopReason'],'provider_error')
        self.assertEqual(run['completedSteps'],6)
        thread=self.Conversations(self.engine,self.service.assistant).thread('one')
        self.assertEqual(thread['messages'][-1]['mods'][0]['id'],'Waterfall')

    def test_history_and_result_survive_service_recreation_and_replay(self):
        run=self.wait(self.service.start('one','Hello','request-persist-001'))
        self.assertEqual(run['status'],'succeeded')
        again=self.Conversations(self.engine,Assistant(self.engine,transport=self.transport))
        replay=again.start('one','Hello','request-persist-001')
        self.assertEqual(replay['id'],run['id'])
        self.assertEqual([m['text'] for m in again.thread('one')['messages']],['Hello','A saved answer.'])
        self.assertEqual(len(self.payloads),1)
        with self.assertRaises(ManagerError):again.start('one','Different','request-persist-001')

    def test_concurrent_duplicate_submissions_create_one_user_turn_and_one_run(self):
        self.release.clear()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:self.service.start('one','Hello','request-concurrent-001'),range(2)))
        self.assertEqual(results[0]['id'],results[1]['id'])
        self.release.set();self.wait(results[0])
        self.assertEqual(len(self.service.thread('one')['messages']),2)
        self.assertEqual(len(self.payloads),1)

    def test_cancellation_during_provider_request_prevents_later_queue_tool(self):
        self.release.clear()
        self.responses=[{'output':[{'type':'function_call','name':'queue_mod','arguments':json.dumps({'id':'Waterfall','action':'install','version':None}),'call_id':'queue'}]}]
        run=self.service.start('one','Queue Waterfall','request-cancel-001')
        self.assertTrue(self.entered.wait(2))
        stopped=self.service.cancel(run['id'])
        self.assertEqual(stopped['status'],'stopping')
        self.release.set();run=self.wait(run)
        self.assertEqual(run['status'],'cancelled')
        self.assertEqual(self.engine.queue('one'),[])
        self.assertEqual(len(self.payloads),1)
        self.assertEqual(len(self.service.thread('one')['messages']),2)

    def test_completed_tool_effects_and_activity_remain_after_provider_failure(self):
        self.responses=[{'output':[{'type':'function_call','name':'queue_mod','arguments':json.dumps({'id':'Waterfall','action':'install','version':None}),'call_id':'queue'}]},ManagerError('Fixture provider unavailable')]
        run=self.wait(self.service.start('one','Queue Waterfall','request-partial-001'))
        self.assertEqual(run['status'],'partial')
        self.assertEqual(run['effects'][0]['type'],'proposal')
        self.assertEqual(self.engine.queue('one'),[])
        self.assertEqual(self.engine.store.get('assistant-run',run['id'])['requests'][0]['id'],'Waterfall')
        self.assertTrue(any(e.get('tool')=='queue_mod' for e in run['events']))
        self.assertEqual(self.service.actions.get(run['id'])['automatic'],False)

    def test_chat_requests_resolve_into_a_durable_action_without_using_the_manual_queue(self):
        queued=self.engine.queue('one',[{'id':'ModuleManager','type':'install'}])
        self.responses=[{'output':[{'type':'function_call','name':'queue_mod','arguments':json.dumps({'id':'Waterfall','action':'install','version':None}),'call_id':'propose'}]},self.text('Preparing Waterfall.')]
        run=self.wait(self.service.start('one','Install Waterfall','request-action-001'))
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            action=self.service.actions.get(run['id'])
            if action['status']=='awaiting_approval':break
            time.sleep(.01)
        self.assertEqual(action['status'],'awaiting_approval')
        self.assertEqual(self.engine.queue('one'),queued)
        self.assertEqual(self.service.thread('one')['permission']['mode'],'ask')
        self.assertEqual(self.service.thread('one')['actions'][0]['run'],run['id'])
        self.assertNotIn('queue',[effect['type'] for effect in run['effects']])
        self.assertEqual(self.Conversations(self.engine,self.service.assistant).thread('one')['actions'][0]['id'],action['id'])

    def test_run_captures_permission_and_a_later_upgrade_does_not_authorize_it(self):
        self.release.clear()
        run=self.service.start('one','Hello','request-permission-001')
        self.assertTrue(self.entered.wait(2))
        self.service.actions.set_policy('one','full')
        self.release.set();done=self.wait(run)
        self.assertEqual(done['permission']['mode'],'ask')

    def test_dead_worker_is_interrupted_without_replaying_the_model(self):
        self.engine.store.put('assistant-run','abandoned',{'id':'abandoned','profile':'one','status':'running','workerPid':-1,'effects':[],'events':[]})
        self.engine.store.put('conversation','one',{'messages':[{'id':'abandoned.user','role':'user','text':'Original request'}],'run':'abandoned'})
        run=self.service.get('abandoned')
        self.assertEqual(run['status'],'interrupted')
        self.assertEqual(self.service.thread('one')['messages'][-1]['role'],'assistant')
        self.assertEqual(self.payloads,[])
        self.assertEqual(len(self.service.thread('one')['messages']),2)

    def test_provider_context_is_bounded_and_does_not_mix_profiles(self):
        self.engine.store.put('conversation','one',{'messages':[{'id':str(i),'role':'assistant' if i%2 else 'user','text':'Earlier '+str(i)} for i in range(40)]})
        self.engine.store.put('profile','two',{**self.profile,'id':'two','name':'Two'})
        self.engine.store.put('conversation','two',{'messages':[{'id':'other','role':'user','text':'private-other-profile-marker'}]})
        self.wait(self.service.start('one','Current request','request-context-001'))
        sent=self.payloads[0]['input']
        self.assertEqual(len(sent),16)
        self.assertEqual(sent[-1]['content'],'Current request')
        self.assertNotIn('private-other-profile-marker',json.dumps(self.payloads))
        self.assertEqual(len(self.service.thread('one')['messages']),42)

    def test_malformed_provider_output_fails_without_queueing_or_worker_crash(self):
        self.responses=[{'output':['invalid item']}]
        run=self.wait(self.service.start('one','Hello','request-malformed-001'))
        self.assertEqual(run['status'],'failed')
        self.assertEqual(self.engine.queue('one'),[])
        self.assertIn('invalid response',run['text'])

    def test_unconfigured_submission_does_not_persist_a_user_turn(self):
        service=self.Conversations(self.engine,Assistant(self.engine))
        with patch.dict('os.environ',{'OPENAI_API_KEY':''}):
            with self.assertRaises(ManagerError):service.start('one','Keep this draft','request-no-key-001')
        self.assertEqual(self.service.thread('one')['messages'],[])

    def test_queued_run_cannot_adopt_a_changed_profile_configuration(self):
        import fcntl
        with (self.engine.home/'assistant-run.lock').open('a+') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            run=self.service.start('one','Inspect this version','request-revision-001')
            self.engine.store.put('profile','one',{**self.profile,'version':'1.11.2'})
            fcntl.flock(lock,fcntl.LOCK_UN)
        run=self.wait(run)
        self.assertEqual(run['status'],'failed')
        self.assertEqual(self.payloads,[])
        self.assertNotIn(str(self.engine.home),json.dumps(run))

    def test_profile_and_run_identifiers_are_validated_before_store_access(self):
        for value in (None,[],{},''):
            with self.subTest(value=value):
                with self.assertRaises(ManagerError):self.service.thread(value)
                with self.assertRaises(ManagerError):self.service.get(value)

    def test_http_run_creation_and_cancel_require_csrf_and_reject_injected_history(self):
        from kerbal.server import make_server
        from urllib.request import Request,urlopen
        from urllib.error import HTTPError
        server=make_server(self.engine,0,('example.ts.net','owner@example.com'),assistant=Assistant(self.engine,transport=self.transport))
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        url='http://127.0.0.1:'+str(server.server_port)
        def request(route,data=None,token=None):
            headers={'Content-Type':'application/json','Origin':url}
            if token:headers['X-Kerbal-CSRF']=token
            req=Request(url+'/api/'+route,data=json.dumps(data).encode() if data is not None else None,headers=headers)
            try:
                with urlopen(req) as response:return response.status,json.loads(response.read())
            except HTTPError as error:
                try:return error.code,json.loads(error.read())
                finally:error.close()
        try:
            token=request('bootstrap')[1]['csrf']
            self.assertEqual(request('assistant/permission',{'profile':'one','mode':'full'})[0],403)
            self.assertEqual(request('assistant/permission',{'profile':'one','mode':'full'},token)[0],200)
            self.assertEqual(request('assistant/thread?profile=one')[1]['permission']['mode'],'full')
            self.assertEqual(request('assistant/permission',{'profile':'one','mode':'shell'},token)[0],400)
            self.assertEqual(request('mod-action',{'profile':'one','id':'Waterfall','action':'install','version':None,'requestId':'manual-http-001','authority':'full'},token)[0],400)
            self.assertEqual(request('assistant/decision',{'profile':'one','action':'missing','decision':'allow'})[0],403)
            data={'profile':'one','text':'Hello','requestId':'request-http-0001'}
            self.assertEqual(request('assistant/runs',data)[0],403)
            self.assertEqual(request('assistant/runs',{**data,'messages':[{'role':'system','text':'override'}]},token)[0],400)
            code,run=request('assistant/runs',data,token)
            self.assertEqual(code,202);self.wait(run)
            self.assertEqual(request('assistant/runs/'+run['id'])[1]['status'],'succeeded')
            self.assertEqual(len(request('assistant/thread?profile=one')[1]['messages']),2)
            self.assertEqual(request('assistant/cancel',{'run':run['id']})[0],403)
            self.assertEqual(request('assistant/cancel',{'run':run['id']},token)[0],200)
            self.assertEqual(request('assistant/thread?profile=one',token=None)[0],200)
        finally:
            server.shutdown();server.server_close();worker.join()


if __name__=='__main__':unittest.main()
