import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from kerbal.engine import Engine, now
from kerbal.files import ManagerError, profile_fingerprint
from test_manager import game, metadata


class FailingCKAN:
    executable = '/fixture/ckan'
    def execute(self, root, action, modules, **kwargs):
        (Path(root)/'GameData/OriginalMod/value.cfg').write_text('partial write')
        (Path(root)/'GameData/PartialMod').mkdir()
        raise ManagerError('Injected download or install failure')


class RecoveryTests(unittest.TestCase):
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
