"""Profile setup/lifecycle boundaries, using only disposable game fixtures."""
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from kerbal.engine import Engine
from kerbal.files import ManagerError
from test_manager import game, metadata


class ProfileTests(unittest.TestCase):
    def archived_managed(self, identifier='purge-test'):
        folder=game(self.engine.home/'profiles'/identifier)
        p={'id':identifier,'name':'Purge test','path':str(folder),'version':'1.12.5','managed':True,'archived':True}
        self.engine.store.put('profile',identifier,p)
        return p,folder

    def test_permanent_deletion_removes_owned_files_and_recovery_but_preserves_other_profiles(self):
        p,folder=self.archived_managed()
        snap=self.engine.snapshot(p)
        other,other_folder=self.archived_managed('preserved')
        result=self.engine.delete_archived_profile(p['id'],'delete-request-001')
        self.assertFalse(folder.exists());self.assertFalse(Path(snap['path']).exists())
        self.assertTrue(other_folder.exists());self.assertTrue(Path(self.source['path']).exists())
        self.assertIsNone(self.engine.store.get('profile',p['id']))
        self.assertEqual(self.engine.delete_archived_profile(p['id'],'delete-request-001'),result)
        with self.assertRaises(ManagerError):self.engine.delete_archived_profile(other['id'],'delete-request-001')

    def test_forgetting_external_profile_does_not_delete_game(self):
        self.engine.archive_profile(self.source['id'])
        result=self.engine.delete_archived_profile(self.source['id'],'delete-external-001')
        self.assertTrue(result['externalFilesPreserved'])
        self.assertTrue(Path(self.source['path']).exists())

    def test_active_profile_and_changed_owned_root_cannot_be_deleted(self):
        with self.assertRaises(ManagerError):self.engine.delete_archived_profile(self.source['id'],'delete-external-002')
        p,folder=self.archived_managed()
        moved=folder.with_name('moved');folder.rename(moved);folder.symlink_to(Path(self.source['path']),target_is_directory=True)
        with self.assertRaises(ManagerError):self.engine.delete_archived_profile(p['id'],'delete-request-002')
        self.assertTrue(moved.exists());self.assertTrue(Path(self.source['path']).exists())

    def test_interrupted_deletion_retries_and_cannot_restore_partially_deleted_profile(self):
        p,folder=self.archived_managed();snap=self.engine.snapshot(p)
        from kerbal import engine as module
        remove=module.shutil.rmtree
        def interrupted(target):
            if Path(target)==Path(snap['path']):raise OSError('Fixture interruption')
            remove(target)
        with patch('kerbal.engine.shutil.rmtree',side_effect=interrupted),self.assertRaises(OSError):
            self.engine.delete_archived_profile(p['id'],'delete-retry-001')
        with self.assertRaises(ManagerError):self.engine.restore_profile(p['id'])
        self.engine.delete_archived_profile(p['id'],'delete-retry-002')
        self.assertEqual(self.engine.delete_archived_profile(p['id'],'delete-retry-001')['deleted'],p['id'])

    def test_replaced_folder_after_interruption_is_preserved(self):
        p,folder=self.archived_managed()
        with patch('kerbal.engine.shutil.rmtree',side_effect=OSError('Fixture interruption')),self.assertRaises(OSError):
            self.engine.delete_archived_profile(p['id'],'delete-replace-001')
        folder.rename(folder.with_name('original'))
        folder.mkdir();(folder/'keep').write_text('replacement')
        with self.assertRaises(ManagerError):self.engine.delete_archived_profile(p['id'],'delete-replace-002')
        self.assertEqual((folder/'keep').read_text(),'replacement')

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.engine = Engine(home=self.root/'manager', catalog_file=metadata(self.root), discover=False)
        self.source = self.engine.register(game(self.root/'source'))

    def tearDown(self): self.temp.cleanup()

    def wait(self, job):
        for _ in range(200):
            current = self.engine.get_job(job['id'])
            if current['status'] not in ('queued', 'running'): return current
            time.sleep(.01)
        self.fail('Fixture job did not finish')

    def test_named_draft_requires_no_installation_and_is_not_writable(self):
        draft = self.engine.draft_profile('Later')
        self.assertTrue(draft['draft'])
        self.assertIsNone(draft['version'])
        self.assertIsNone(draft['path'])
        self.engine.switch(draft['id'])
        state = self.engine.bootstrap()
        self.assertEqual(state['active'], draft['id'])
        self.assertEqual(state['inventory'], {'managed': [], 'unmanaged': []})
        with self.assertRaisesRegex(ManagerError, 'Configure'):
            self.engine.writable(draft['id'])

    def test_configuring_preserves_draft_identity_and_detected_version(self):
        draft = self.engine.draft_profile('Exploration')
        with patch('kerbal.files.check_space'):
            job = self.wait(self.engine.create_profile('Exploration', self.source['id'], target_id=draft['id']))
        self.assertEqual(job['status'], 'succeeded', job.get('message'))
        configured = self.engine.profile(draft['id'])
        self.assertFalse(configured.get('draft', False))
        self.assertEqual(configured['version'], '1.12.5')
        self.assertEqual(Path(configured['path']), self.engine.home/'profiles'/draft['id'])
        self.assertFalse((Path(configured['path'])/'GameData/OriginalMod').exists())
        self.assertTrue((Path(self.source['path'])/'GameData/OriginalMod/value.cfg').exists())

    def test_failed_configuration_keeps_draft_and_source_unchanged(self):
        draft = self.engine.draft_profile('Retry')
        with patch('kerbal.engine.copy_profile', side_effect=ManagerError('fixture copy failed')):
            job = self.wait(self.engine.create_profile('Retry', self.source['id'], target_id=draft['id']))
        self.assertEqual(job['status'], 'failed')
        self.assertTrue(self.engine.profile_record(draft['id'])['draft'])
        self.assertIsNone(self.engine.profile_record(draft['id'])['path'])
        with self.assertRaises(ManagerError):
            self.engine.create_profile('Overwrite', self.source['id'], target_id=self.source['id'])

    def test_archive_is_reversible_and_does_not_delete_files_or_queue(self):
        draft = self.engine.draft_profile('Keep')
        self.engine.store.put('queue', self.source['id'], [{'id':'saved-request'}])
        self.engine.archive_profile(self.source['id'])
        state = self.engine.bootstrap()
        self.assertNotIn(self.source['id'], [p['id'] for p in state['profiles']])
        self.assertIn(self.source['id'], [p['id'] for p in state['archivedProfiles']])
        self.assertTrue(Path(self.source['path']).exists())
        self.engine.restore_profile(self.source['id'])
        self.assertEqual(self.engine.store.get('queue', self.source['id']), [{'id':'saved-request'}])
        self.assertFalse(self.engine.profile_record(self.source['id']).get('archived', False))

    def test_order_rename_validation_and_busy_state(self):
        draft = self.engine.draft_profile('Two')
        self.engine.edit_profile(draft['id'], 'Renamed')
        order = [draft['id'], self.source['id']]
        self.engine.order_profiles(order)
        self.assertEqual([p['id'] for p in self.engine.bootstrap()['profiles']], order)
        with self.assertRaises(ManagerError): self.engine.order_profiles([draft['id'], draft['id']])
        with self.assertRaises(ManagerError): self.engine.edit_profile(draft['id'], ' ')
        self.engine.store.put('job','busy',{'id':'busy','status':'running'})
        for action in (lambda:self.engine.draft_profile('Blocked'), lambda:self.engine.archive_profile(draft['id']), lambda:self.engine.edit_profile(draft['id'],'Blocked'), lambda:self.engine.switch(draft['id'])):
            with self.assertRaises(ManagerError): action()

    def test_external_version_change_requires_explicit_redetection(self):
        (Path(self.source['path'])/'readme.txt').write_text('Version 1.8.1\n')
        with self.assertRaisesRegex(ManagerError, 'version'):
            self.engine.profile(self.source['id'])
        self.assertFalse(self.engine.bootstrap()['profiles'][0]['available'])
        refreshed=self.engine.register(self.source['path'])
        self.assertEqual(refreshed['version'],'1.8.1')
        self.assertEqual(self.engine.profile(self.source['id'])['version'],'1.8.1')

    def test_stale_queue_update_cannot_overwrite_a_newer_request(self):
        root=game(self.engine.home/'profiles'/'writable')
        self.engine.store.put('profile','writable',{'id':'writable','name':'Writable','path':str(root),'version':'1.12.5','managed':True})
        first=self.engine.queue('writable',[{'id':'ModuleManager','type':'install'}],expected=[])
        with self.assertRaisesRegex(ManagerError,'changed'):
            self.engine.queue('writable',[{'id':'Waterfall','type':'install'}],expected=[])
        self.assertEqual(self.engine.queue('writable'),first)

    def test_bootstrap_can_read_another_profile_without_changing_selection(self):
        draft=self.engine.draft_profile('Separate')
        self.engine.switch(self.source['id'])
        state=self.engine.bootstrap(draft['id'])
        self.assertEqual(state['active'],draft['id'])
        self.assertEqual(state['inventory'],{'managed':[],'unmanaged':[]})
        self.assertEqual(self.engine.store.get('setting','active'),self.source['id'])

    def test_review_reloads_used_and_expired_plan_state(self):
        from kerbal.engine import now
        record={'id':'review','profile':self.source['id'],'created':now(),'used':True,'changes':[]}
        self.engine.store.put('plan','review',record)
        self.assertTrue(self.engine.review_plan('review')['used'])
        record.update(created='2020-01-01T00:00:00+00:00',used=False)
        self.engine.store.put('plan','review',record)
        self.assertTrue(self.engine.review_plan('review')['expired'])
