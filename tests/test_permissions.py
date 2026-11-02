import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from kerbal.engine import Engine
from kerbal.files import ManagerError
from test_manager import game, metadata


class FixtureCKAN:
    executable = '/fixture/ckan'
    def __init__(self):
        self.catalog = None
        self.entered = threading.Event()
        self.release = threading.Event(); self.release.set()
        self.executions = 0
    def output(self, action, modules):
        names = [m.split('=')[0] for m in modules]
        if action == 'install' and 'Waterfall' in names and 'ModuleManager' not in names: names.insert(0,'ModuleManager')
        return 'About to '+action+':\n'+''.join(' * '+self.catalog.metadata(identifier)['name']+' '+self.catalog.metadata(identifier)['version']+'\n' for identifier in names)+'Continue? [Y/n]'
    def preview(self, root, action, modules):
        self.entered.set()
        if not self.release.wait(5): raise ManagerError('Fixture timed out')
        return self.output(action,modules)
    def execute(self, root, action, modules, approve, **kwargs):
        approve(self.output(action,modules))
        if kwargs['cancelled'](): raise ManagerError('Cancelled fixture')
        self.executions += 1
        file=Path(root)/'CKAN/registry.json'
        state=json.loads(file.read_text()) if file.exists() else {'installed_modules':{}}
        for value in modules:
            identifier=value.split('=')[0]
            if action=='install':
                target=Path(root)/'GameData'/identifier/'fixture.cfg';target.parent.mkdir(parents=True,exist_ok=True);target.write_text('installed')
                state['installed_modules'][identifier]={'source_module':self.catalog.metadata(identifier),'installed_files':{str(target.relative_to(root)):{}}}
            else:
                record=state['installed_modules'].pop(identifier,None)
                for relative in (record or {}).get('installed_files',{}):(Path(root)/relative).unlink(missing_ok=True)
        file.parent.mkdir(exist_ok=True);file.write_text(json.dumps(state))


class PermissionTests(unittest.TestCase):
    def test_public_action_reads_only_its_own_job_progress(self):
        action = {'id':'progress-test','profile':'one','job':'progress-job','status':'applying'}
        self.engine.store.put('job','progress-job',{'chatAction':action['id'],'profile':'one','status':'succeeded','progress':{'phase':'download','percent':42},'log':'private operation output'})
        public = self.service.public(action)
        self.assertEqual(public['progress']['percent'],42)
        self.assertNotIn('log',public)
        action['profile']='another-profile'
        self.assertNotIn('progress',self.service.public(action))

    def setUp(self):
        from kerbal.permissions import ChatActions
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.space=patch('kerbal.files.shutil.disk_usage',return_value=type('Usage',(),{'free':20*1024**3})());self.space.start();self.addCleanup(self.space.stop)
        self.ckan=FixtureCKAN();root=Path(self.temp.name)
        self.engine=Engine(home=root/'state',catalog_file=metadata(root),ckan=self.ckan,discover=False);self.ckan.catalog=self.engine.catalog
        for identifier in ('one','two'):
            folder=game(self.engine.home/'profiles'/identifier)
            self.engine.store.put('profile',identifier,{'id':identifier,'name':identifier,'path':str(folder),'version':'1.12.5','managed':True})
        self.service=ChatActions(self.engine)
    def tearDown(self):
        if hasattr(self,'ckan'):
            self.ckan.release.set()
            deadline=time.monotonic()+5
            while any(j['status'] in ('queued','running') for j in self.engine.store.all('job')) and time.monotonic()<deadline:time.sleep(.01)
            for worker in list(getattr(self.service,'workers',[])):worker.join(5)
    def wait(self, action, statuses=('awaiting_approval','completed','declined','failed','interrupted')):
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            action=self.service.get(action['id'])
            if action['status'] in statuses:return action
            time.sleep(.01)
        self.fail('Action did not settle: '+str(action))
    def begin(self, mode='ask', requests=None, identifier='permission-run-0001'):
        policy=self.service.set_policy('one',mode)
        return self.service.begin('one',requests or [{'id':'Waterfall','type':'install'}],identifier,policy)
    def test_ask_is_default_and_policy_updates_are_idempotent_and_profile_bound(self):
        self.assertEqual(self.service.policy('one')['mode'],'ask')
        first=self.service.set_policy('one','full')
        self.assertEqual(self.service.set_policy('one','full'),first)
        self.assertEqual(self.service.policy('two')['mode'],'ask')
        with self.assertRaises(ManagerError):self.service.set_policy('one','anything')
    def test_ask_resolves_dependencies_but_waits_for_approval_and_preserves_manual_queue(self):
        queued=self.engine.queue('one',[{'id':'ModuleManager','type':'install'}])
        action=self.wait(self.begin())
        self.assertEqual(action['status'],'awaiting_approval')
        self.assertEqual({m['id'] for m in action['changes']},{'ModuleManager','Waterfall'})
        self.assertEqual(self.ckan.executions,0)
        done=self.wait(self.service.decide('one',action['id'],'allow'),('completed','failed'))
        self.assertEqual(done['status'],'completed')
        self.assertEqual(self.engine.queue('one'),queued)
        self.assertEqual(self.engine.installed_metadata(self.engine.profile('two')), {})
    def test_full_access_applies_with_recovery_and_no_manual_queue_roundtrip(self):
        action=self.wait(self.begin('full'),('completed','failed'))
        self.assertEqual(action['status'],'completed')
        self.assertEqual(self.ckan.executions,1)
        self.assertTrue(self.engine.snapshots('one'))
        self.assertTrue(action['verified'])
    def test_automatic_additions_ask_before_removals_and_full_can_remove(self):
        self.assertEqual(self.wait(self.begin('auto'),('completed','failed'))['status'],'completed')
        action=self.wait(self.begin('auto',[{'id':'Waterfall','type':'remove'}],'permission-remove-001'))
        self.assertEqual(action['status'],'awaiting_approval')
        self.service.decide('one',action['id'],'decline')
        done=self.wait(self.begin('full',[{'id':'Waterfall','type':'remove'}],'permission-remove-002'),('completed','failed'))
        self.assertEqual(done['status'],'completed')
        self.assertNotIn('Waterfall',self.engine.installed_metadata(self.engine.profile('one')))
    def test_direct_install_is_one_action_without_changing_chat_permission_or_manual_queue(self):
        queued=self.engine.queue('one',[{'id':'ModuleManager','type':'install'}])
        action=self.service.begin_manual('one','Waterfall','install',None,'manual-install-001')
        done=self.wait(action,('completed','failed'))
        self.assertEqual(done['status'],'completed')
        self.assertEqual(done['origin'],'manual')
        self.assertEqual(self.service.policy('one')['mode'],'ask')
        self.assertEqual(self.engine.queue('one'),queued)

    def test_direct_removal_asks_for_a_decision_independently_of_chat_full_access(self):
        self.assertEqual(self.wait(self.begin('full'),('completed','failed'))['status'],'completed')
        action=self.service.begin_manual('one','Waterfall','remove',None,'manual-removal-001')
        self.assertEqual(self.wait(action)['status'],'awaiting_approval')

    def test_concurrent_approval_and_replay_start_only_one_apply_job(self):
        action=self.wait(self.begin())
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:self.service.decide('one',action['id'],'allow'),range(2)))
        done=self.wait(results[0],('completed','failed'))
        self.assertEqual(done['status'],'completed')
        self.assertEqual(self.ckan.executions,1)
        self.assertEqual(self.service.decide('one',action['id'],'allow')['status'],'completed')
    def test_decline_and_cross_profile_requests_cannot_apply(self):
        action=self.wait(self.begin())
        with self.assertRaises(ManagerError):self.service.decide('two',action['id'],'allow')
        self.assertEqual(self.service.decide('one',action['id'],'decline')['status'],'declined')
        with self.assertRaises(ManagerError):self.service.decide('one',action['id'],'allow')
        self.assertEqual(self.ckan.executions,0)
    def test_policy_downgrade_and_upgrade_do_not_retroactively_grant_access(self):
        for initial,updated in [('full','ask'),('ask','full')]:
            self.ckan.entered.clear();self.ckan.release.clear()
            action=self.begin(initial,identifier='permission-'+initial+'-001')
            self.assertTrue(self.ckan.entered.wait(2))
            self.service.set_policy('one',updated);self.ckan.release.set()
            self.assertEqual(self.wait(action)['status'],'awaiting_approval')
            self.service.decide('one',action['id'],'decline')
        self.assertEqual(self.ckan.executions,0)
    def test_regrant_does_not_revive_an_inflight_automatic_grant(self):
        self.ckan.release.clear()
        action=self.begin('full',identifier='permission-regrant-001')
        self.assertTrue(self.ckan.entered.wait(2))
        self.service.set_policy('one','ask');self.service.set_policy('one','full')
        self.ckan.release.set()
        self.assertEqual(self.wait(action)['status'],'awaiting_approval')
        self.assertEqual(self.ckan.executions,0)

    def test_cancel_remains_effective_when_job_linking_races_it(self):
        action=self.wait(self.begin())
        record=self.engine.store.get('chat-action',action['id'])
        record.update(status='starting',phase='apply',job=None)
        self.engine.store.put('chat-action',action['id'],record)
        self.service.decide('one',action['id'],'cancel')
        self.service.update(action['id'],status='applying')
        self.assertTrue(self.service.cancelled(action['id']))

    def test_cancellation_from_another_server_reaches_the_owned_plan_job(self):
        self.ckan.release.clear()
        action=self.begin(identifier='permission-cross-cancel')
        self.assertTrue(self.ckan.entered.wait(2))
        other=Engine(home=self.engine.home,catalog_file=self.engine.catalog.file,ckan=self.ckan,discover=False)
        type(self.service)(other).decide('one',action['id'],'cancel')
        self.ckan.release.set()
        self.assertEqual(self.wait(action,('cancelled','failed'))['status'],'cancelled')
        self.assertEqual(self.ckan.executions,0)

    def test_stale_plan_fails_without_executing_and_restart_does_not_replay(self):
        action=self.wait(self.begin())
        root=Path(self.engine.profile('one')['path']);(root/'GameData/OriginalMod/value.cfg').write_text('external')
        done=self.wait(self.service.decide('one',action['id'],'allow'),('failed','completed'))
        self.assertEqual(done['status'],'failed');self.assertEqual(self.ckan.executions,0)
        self.assertEqual(type(self.service)(self.engine).get(action['id'])['status'],'failed')
    def test_interrupted_submission_is_not_replayed(self):
        action=self.wait(self.begin())
        record=self.engine.store.get('chat-action',action['id']);record.update(status='starting',workerPid=99999999,job=None)
        self.engine.store.put('chat-action',action['id'],record)
        self.assertEqual(type(self.service)(self.engine).get(action['id'])['status'],'interrupted')
        self.assertEqual(self.ckan.executions,0)
    def test_live_worker_handoff_uses_heartbeat_after_a_long_resolution(self):
        from datetime import datetime,timedelta,timezone
        entered=threading.Event();release=threading.Event();original=self.service.wait_job
        def handoff(identifier,job):
            result=original(identifier,job)
            record=self.engine.store.get('chat-action',identifier)
            record['updated']=(datetime.now(timezone.utc)-timedelta(seconds=90)).isoformat()
            record['heartbeat']=datetime.now(timezone.utc).isoformat()
            self.engine.store.put('chat-action',identifier,record)
            entered.set();release.wait(3)
            return result
        with patch.object(self.service,'wait_job',side_effect=handoff):
            action=self.begin(identifier='permission-long-plan')
            try:
                self.assertTrue(entered.wait(2))
                self.assertEqual(self.service.get(action['id'])['status'],'resolving')
            finally:release.set()
            self.assertEqual(self.wait(action)['status'],'awaiting_approval')

    def test_durable_cross_server_cancellation_has_cancelled_job_status(self):
        entered=threading.Event()
        def work(report,cancelled,job):
            entered.set()
            deadline=time.monotonic()+3
            while not cancelled() and time.monotonic()<deadline:time.sleep(.01)
            raise ManagerError('Stopped fixture')
        job=self.engine.start('Cancellation fixture','one',work)
        self.assertTrue(entered.wait(2))
        other=Engine(home=self.engine.home,catalog_file=self.engine.catalog.file,ckan=self.ckan,discover=False)
        other.cancel(job['id'])
        deadline=time.monotonic()+3
        while self.engine.get_job(job['id'])['status'] in ('queued','running') and time.monotonic()<deadline:time.sleep(.01)
        self.assertEqual(self.engine.get_job(job['id'])['status'],'cancelled')

    def test_chat_plan_cannot_be_applied_through_uncoordinated_engine_entry(self):
        action=self.wait(self.begin())
        record=self.engine.store.get('chat-action',action['id'])
        with self.assertRaises(ManagerError):self.engine.apply(record['plan'])
        self.assertEqual(self.ckan.executions,0)
