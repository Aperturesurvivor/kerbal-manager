"""Fresh-install metadata and bundled-client behavior without an owner's state."""
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from kerbal.ckan import CKAN, discover_ckan
from kerbal.engine import Engine
from kerbal.files import ManagerError
from test_manager import metadata


class PackagingTests(unittest.TestCase):
    def test_catalog_initialization_runs_once_without_a_profile_or_game_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);cached=root/'new-catalog.json';entered=threading.Event();finish=threading.Event()
            class Client:
                executable='fixture-ckan'
                calls=0
                def refresh_global(self):
                    self.calls+=1;entered.set();finish.wait(2)
                    cached.write_bytes(metadata(root).read_bytes())
            client=Client();engine=Engine(home=root/'manager',catalog_file=cached,ckan=client,discover=False)
            engine.initialize_catalog();self.assertTrue(entered.wait(1));engine.initialize_catalog()
            initial=engine.bootstrap();self.assertTrue(initial['catalog']['loading']);self.assertEqual(initial['profiles'],[])
            finish.set();deadline=time.monotonic()+2
            while engine.catalog_startup['loading'] and time.monotonic()<deadline:time.sleep(.01)
            final=engine.bootstrap();self.assertTrue(final['catalog']['available']);self.assertFalse(final['catalog']['loading'])
            self.assertEqual(client.calls,1);self.assertEqual(engine.store.all('job'),[]);self.assertEqual(engine.store.all('profile'),[])
            engine.initialize_catalog();self.assertEqual(client.calls,1)

    def test_failed_first_download_preserves_startup_and_releases_retry_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            class Client:
                executable='fixture-ckan'
                def refresh_global(self):raise ManagerError('private upstream detail')
            engine=Engine(home=root/'manager',catalog_file=root/'absent.json',ckan=Client(),discover=False)
            engine.initialize_catalog();deadline=time.monotonic()+2
            while engine.catalog_startup['loading'] and time.monotonic()<deadline:time.sleep(.01)
            state=engine.bootstrap()
            self.assertFalse(state['catalog']['available']);self.assertIn('error',state['catalog'])
            self.assertNotIn('private upstream detail',state['catalog']['error'])
            self.assertTrue(engine.catalog_startup_lock.acquire(blocking=False));engine.catalog_startup_lock.release()

    def test_bundled_ckan_is_found_without_homebrew_or_an_installed_ckan_app(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);module=root/'Vector.app/Contents/Resources/kerbal/ckan.py';module.parent.mkdir(parents=True)
            binary=root/'Vector.app/Contents/Resources/CKAN/CKAN-CmdLine';binary.parent.mkdir(parents=True);binary.write_text('fixture');binary.chmod(0o700)
            with patch.dict(os.environ,{'PATH':''},clear=True),patch('kerbal.ckan.__file__',str(module)):
                self.assertEqual(discover_ckan(),str(binary.resolve()))

    def test_global_catalog_update_does_not_accept_game_mutation_arguments(self):
        client=CKAN('/fixture/ckan')
        with patch('kerbal.ckan.subprocess.run') as run:
            run.return_value.returncode=0;client.refresh_global()
            self.assertEqual(run.call_args.args[0],['/fixture/ckan','update','--game','KSP','--headless'])
            self.assertNotIn('--gamedir',run.call_args.args[0])


if __name__=='__main__':unittest.main()
