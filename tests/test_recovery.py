import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from kerbal.engine import Engine, now
from kerbal.files import ManagerError, profile_fingerprint, stage_restore, managed_root, tree_bytes, RESERVE
from test_manager import game, metadata


class FailingCKAN:
    executable = '/fixture/ckan'
    def execute(self, root, action, modules, **kwargs):
        (Path(root)/'GameData/OriginalMod/value.cfg').write_text('partial write')
        (Path(root)/'GameData/PartialMod').mkdir()
        raise ManagerError('Injected download or install failure')


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.space = patch('kerbal.files.shutil.disk_usage', return_value=type('Usage', (), {'free': 20*1024**3})())
        self.space.start()

    def tearDown(self):
        self.space.stop()

    def fixture(self, temp):
        home=Path(temp)/'state'
        engine=Engine(home=home,catalog_file=metadata(Path(temp)),ckan=FailingCKAN(),discover=False)
        root=game(home/'profiles/test')
        profile={'id':'test','name':'Test','path':str(root),'version':'1.12.5','managed':True}
        engine.store.put('profile','test',profile)
        return engine,root,profile

    def test_restore_covers_ships_and_removes_new_missions_but_preserves_saves(self):
        with tempfile.TemporaryDirectory() as temp:
            engine,root,profile=self.fixture(temp)
            (root/'Ships/VAB').mkdir(parents=True)
            (root/'Ships/VAB/example.craft').write_text('original craft')
            snap=engine.snapshot(profile)
            (root/'Ships/VAB/example.craft').write_text('changed craft')
            (root/'Missions').mkdir()
            (root/'Missions/new.ksm').write_text('new mission')
            (root/'saves/career/persistent.sfs').write_text('current progress')
            stage_restore(root,snap['path'])
            self.assertEqual((root/'Ships/VAB/example.craft').read_text(),'original craft')
            self.assertFalse((root/'Missions').exists())
            self.assertEqual((root/'saves/career/persistent.sfs').read_text(),'current progress')

    def test_legacy_recovery_point_does_not_remove_uncovered_ships(self):
        with tempfile.TemporaryDirectory() as temp:
            engine,root,profile=self.fixture(temp)
            snap=engine.snapshot(profile)
            (Path(snap['path'])/'.vector-recovery.json').unlink(missing_ok=True)
            (root/'Ships').mkdir()
            (root/'Ships/retained.craft').write_text('keep')
            stage_restore(root,snap['path'])
            self.assertEqual((root/'Ships/retained.craft').read_text(),'keep')

    def test_extended_roots_and_settings_participate_in_drift_detection(self):
        with tempfile.TemporaryDirectory() as temp:
            _,root,_=self.fixture(temp)
            before=profile_fingerprint(root)
            (root/'Ships').mkdir(); (root/'Ships/test.craft').write_text('craft')
            self.assertNotEqual(profile_fingerprint(root),before)
            before=profile_fingerprint(root)
            (root/'settings.cfg').write_text('changed settings')
            self.assertNotEqual(profile_fingerprint(root),before)

    def test_extended_recovery_roots_reject_nested_symlinks(self):
        with tempfile.TemporaryDirectory() as temp:
            engine,root,profile=self.fixture(temp)
            outside=Path(temp)/'outside';outside.mkdir()
            (root/'Ships').mkdir();(root/'Ships/linked').symlink_to(outside,target_is_directory=True)
            with self.assertRaises(ManagerError):managed_root(profile,engine.home)

    def test_unprotected_install_destinations_are_rejected_before_apply_starts(self):
        for target in ('GameRoot','Unknown','GameData/../saves','/GameData',None,''):
            with self.subTest(target=target),tempfile.TemporaryDirectory() as temp:
                engine,root,profile=self.fixture(temp)
                catalog=engine.catalog.file
                data=json.loads(catalog.read_text())
                data['available_modules']['Waterfall']['module_version']['0.11.0']['install']=[{'file':'payload','install_to':target}]
                catalog.write_text(json.dumps(data));engine.catalog.load()
                requests=[{'id':'Waterfall','type':'install','version':'0.11.0'}]
                engine.store.put('queue','test',requests)
                engine.store.put('plan','test',{'id':'test','profile':'test','action':'install','requests':requests,'changes':[{'id':'Waterfall','name':'Waterfall','version':'0.11.0','type':'install'}],'used':False,'created':now(),'catalog':engine.catalog.fingerprint,'fingerprint':profile_fingerprint(root)})
                with self.assertRaisesRegex(ManagerError,'recovery'):
                    engine.apply('test')
                self.assertEqual(engine.store.all('job'),[])

    def test_omitted_install_to_defaults_to_gamedata_like_ckan_modulemanager(self):
        with tempfile.TemporaryDirectory() as temp:
            engine,root,profile=self.fixture(temp)
            data=json.loads(engine.catalog.file.read_text())
            data['available_modules']['Waterfall']['module_version']['0.11.0']['install']=[{'find_regexp':r'ModuleManager.*\.dll$', 'find_matches_files':True}]
            engine.catalog.file.write_text(json.dumps(data))
            engine.check_recovery_coverage(profile,[{'id':'Waterfall','version':'0.11.0','type':'install'}])
            (root/'CKAN').mkdir()
            (root/'CKAN/registry.json').write_text(json.dumps({'installed_modules':{'ModuleManager':{'source_module':{'identifier':'ModuleManager','version':'4.2.3','install':[{'find_regexp':r'ModuleManager.*\.dll$', 'find_matches_files':True}]},'installed_files':{'GameData/ModuleManager.4.2.3.dll':{}}}}}))
            engine.check_recovery_coverage(profile,[{'id':'ModuleManager','version':'4.2.3','type':'remove'}])

    def test_removal_of_registered_paths_outside_coverage_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            engine,root,profile=self.fixture(temp)
            (root/'CKAN').mkdir()
            (root/'CKAN/registry.json').write_text(json.dumps({'installed_modules':{'Custom':{'source_module':{'identifier':'Custom','version':'1'},'installed_files':{'saves/career/persistent.sfs':{}}}}}))
            with self.assertRaisesRegex(ManagerError,'recovery'):
                engine.check_recovery_coverage(profile,[{'id':'Custom','version':'1','type':'remove'}])

    def test_invalid_recovery_manifest_cannot_target_saves(self):
        with tempfile.TemporaryDirectory() as temp:
            engine,root,profile=self.fixture(temp);snap=engine.snapshot(profile)
            (Path(snap['path'])/'.vector-recovery.json').write_text(json.dumps({'version':1,'roots':['saves']}))
            with self.assertRaises(ManagerError):stage_restore(root,snap['path'])
            self.assertEqual((root/'saves/career/persistent.sfs').read_text(),'career data')

    def test_destination_rename_cannot_escape_recovery_roots(self):
        for rename in ('', '.', '..', '../saves', 'nested/file', 'nested\\file', '\x00bad'):
            with self.subTest(rename=rename),tempfile.TemporaryDirectory() as temp:
                engine,root,profile=self.fixture(temp)
                data=json.loads(engine.catalog.file.read_text())
                data['available_modules']['Waterfall']['module_version']['0.11.0']['install']=[{'file':'payload','install_to':'GameData','as':rename}]
                engine.catalog.file.write_text(json.dumps(data))
                with self.assertRaisesRegex(ManagerError,'recovery'):
                    engine.check_recovery_coverage(profile,[{'id':'Waterfall','version':'0.11.0','type':'install'}])

    def test_preflight_reserves_both_snapshot_and_restore_staging_before_ckan(self):
        class TrackingCKAN(FailingCKAN):
            called=False
            def execute(self,*args,**kwargs):
                self.called=True;return super().execute(*args,**kwargs)
        with tempfile.TemporaryDirectory() as temp:
            engine,root,profile=self.fixture(temp);engine.ckan=TrackingCKAN()
            (root/'GameData/OriginalMod/bulk.bin').write_bytes(b'x'*1024**2)
            requests=[{'id':'Waterfall','type':'install','version':'0.11.0'}]
            engine.store.put('queue','test',requests);engine.catalog.load()
            plan={'id':'space','profile':'test','action':'install','requests':requests,'changes':[{'id':'Waterfall','name':'Waterfall','version':'0.11.0','type':'install','size':0}],'used':False,'created':now(),'catalog':engine.catalog.fingerprint,'fingerprint':profile_fingerprint(root)}
            engine.store.put('plan','space',plan)
            covered=tree_bytes(root/'GameData')+tree_bytes(root/'settings.cfg')
            with patch('kerbal.files.shutil.disk_usage',return_value=type('Usage',(),{'free':RESERVE+covered+10000})()):
                job=engine.apply('space');deadline=time.monotonic()+4
                while (job:=engine.get_job(job['id']))['status'] in ('queued','running') and time.monotonic()<deadline:time.sleep(.01)
            self.assertEqual(job['status'],'failed')
            self.assertFalse(engine.ckan.called)
            self.assertEqual(engine.snapshots('test'),[])
            self.assertEqual((root/'GameData/OriginalMod/value.cfg').read_text(),'original')

    def test_failed_apply_restores_actual_files_and_preserves_saves(self):
        with tempfile.TemporaryDirectory() as temp:
            home=Path(temp)/'state'
            engine=Engine(home=home,catalog_file=metadata(Path(temp)),ckan=FailingCKAN(),discover=False)
            root=game(home/'profiles/test')
            profile={'id':'test','name':'Test','path':str(root),'version':'1.12.5','managed':True}
            engine.store.put('profile','test',profile)
            requests=[{'id':'Waterfall','type':'install','version':'0.11.0'}]
            engine.store.put('queue','test',requests)
            engine.catalog.load()
            plan={'id':'test','profile':'test','action':'install','requests':requests,'changes':[{'id':'Waterfall','name':'Waterfall Core','version':'0.11.0','type':'install','size':1}], 'used':False,'created':now(),'catalog':engine.catalog.fingerprint,'fingerprint':profile_fingerprint(root)}
            engine.store.put('plan','test',plan)
            with patch('kerbal.files.shutil.disk_usage',return_value=type('Usage',(),{'free':20*1024**3})()):
                job=engine.apply('test');deadline=time.monotonic()+10
                while (job:=engine.get_job(job['id']))['status'] in ('queued','running') and time.monotonic()<deadline:time.sleep(.02)
            self.assertEqual(job['status'],'failed')
            self.assertIn('previous mod setup was restored',job['message'])
            self.assertEqual((root/'GameData/OriginalMod/value.cfg').read_text(),'original')
            self.assertFalse((root/'GameData/PartialMod').exists())
            self.assertEqual((root/'saves/career/persistent.sfs').read_text(),'career data')
            self.assertTrue(engine.snapshots('test'))
            self.assertFalse(engine.profile('test').get('needsRecovery'))

    def test_interrupted_apply_requires_recovery_before_new_writes(self):
        with tempfile.TemporaryDirectory() as temp:
            home=Path(temp)/'state';catalog=metadata(Path(temp))
            engine=Engine(home=home,catalog_file=catalog,ckan=FailingCKAN(),discover=False)
            root=game(home/'profiles/test')
            engine.store.put('profile','test',{'id':'test','name':'Test','path':str(root),'version':'1.12.5','managed':True})
            engine.store.put('job','interrupted',{'id':'interrupted','profile':'test','label':'Apply','status':'running','snapshot':'saved','workerPid':-1})
            restored=Engine(home=home,catalog_file=catalog,ckan=FailingCKAN(),discover=False)
            self.assertEqual(restored.get_job('interrupted')['status'],'interrupted')
            self.assertTrue(restored.profile('test')['needsRecovery'])
            with self.assertRaises(ManagerError):restored.writable('test')


if __name__=='__main__':unittest.main()
