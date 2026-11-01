"""Game acquisition, discovery and isolation checks; no real accounts used."""
import json
from pathlib import Path
import tempfile
import time
import sys
import hashlib
import unittest
from unittest.mock import patch

from kerbal.engine import Engine
from kerbal.files import ManagerError
from kerbal.games import discover_games, qr_svg, GameLibrary
from test_manager import game, metadata


class GameTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.engine = Engine(home=self.root/'manager', catalog_file=metadata(self.root), discover=False)
        self.space = patch('kerbal.games.check_space')
        self.space.start()

    def tearDown(self):
        self.space.stop(); self.temp.cleanup()

    def wait(self, job):
        for _ in range(300):
            current = self.engine.get_job(job['id'])
            if current['status'] not in ('queued', 'running'):
                return current
            time.sleep(.01)
        self.fail('Game preparation did not finish')

    def test_discovery_reads_additional_steam_libraries_and_ignores_leftovers(self):
        home = self.root/'user'
        steam = home/'Library/Application Support/Steam/steamapps'
        steam.mkdir(parents=True)
        extra = self.root/'another library'
        game(extra/'steamapps/common/Custom KSP Folder')
        (extra/'steamapps/appmanifest_220200.acf').write_text('"AppState" { "installdir" "Custom KSP Folder" }')
        (steam/'libraryfolders.vdf').write_text('"libraryfolders" { "1" { "path" '+json.dumps(str(extra))+' } }')
        (steam/'common/Kerbal Space Program').mkdir(parents=True)
        found = discover_games(home)
        own = [item for item in found if Path(item['path']).is_relative_to(self.root)]
        self.assertEqual(len(own), 1)
        self.assertEqual(own[0]['version'], '1.12.5')
        self.assertEqual(own[0]['source'], 'Steam')

    def test_epic_metadata_finds_the_actual_game_folder(self):
        home = self.root/'user'; source = game(self.root/'epic-game')
        manifests = home/'Library/Application Support/Epic/EpicGamesLauncher/Data/Manifests'
        manifests.mkdir(parents=True)
        (manifests/'owned.item').write_text(json.dumps({'DisplayName':'Kerbal Space Program', 'InstallLocation':str(source)}))
        found = discover_games(home)
        self.assertTrue(any(item['path']==str(source) and item['source']=='Epic' for item in found))

    def test_locating_source_does_not_create_a_sidebar_profile(self):
        before = self.engine.store.all('profile')
        state = self.engine.add_game_source(str(game(self.root/'source')))
        self.assertEqual(self.engine.store.all('profile'), before)
        self.assertTrue(next(v for v in state['versions'] if v['version']=='1.12.5')['detected'])

    def test_local_game_is_prepared_once_and_profiles_are_independent(self):
        source = game(self.root/'source')
        self.engine.add_game_source(str(source))
        one = self.engine.draft_profile('One')
        first = self.wait(self.engine.prepare_game_profile(one['id'], '1.12.5'))
        self.assertEqual(first['status'], 'succeeded', first.get('message'))
        base = self.engine.games.root/'macos-1.12.5'
        self.assertFalse((base/'GameData/OriginalMod').exists())
        self.assertFalse((base/'settings.cfg').exists())
        self.assertEqual(list((base/'saves').iterdir()), [])
        two = self.engine.draft_profile('Two')
        second = self.wait(self.engine.prepare_game_profile(two['id'], '1.12.5'))
        self.assertEqual(second['status'], 'succeeded', second.get('message'))
        first_file = Path(first['result']['path'])/'GameData/Squad/stock.cfg'
        second_file = Path(second['result']['path'])/'GameData/Squad/stock.cfg'
        first_file.write_text('Changed in profile one')
        self.assertEqual(second_file.read_text(), 'stock')
        self.assertEqual((base/'GameData/Squad/stock.cfg').read_text(), 'stock')
        self.assertEqual((source/'GameData/OriginalMod/value.cfg').read_text(), 'original')
        self.assertNotEqual(first_file.stat().st_ino, second_file.stat().st_ino)
        self.assertEqual(len([d for d in self.engine.games.root.iterdir() if not d.name.startswith('.')]), 1)

    def test_delete_cached_version_preserves_profiles_sources_and_is_idempotent(self):
        source=game(self.root/'source');self.engine.add_game_source(str(source))
        draft=self.engine.draft_profile('Keep me')
        result=self.wait(self.engine.prepare_game_profile(draft['id'],'1.12.5'))
        self.assertEqual(result['status'],'succeeded')
        profile=Path(result['result']['path'])
        state=self.engine.game_versions()
        cached=next(v for v in state['versions'] if v['version']=='1.12.5')
        self.assertEqual(cached['profiles'][0]['name'],'Keep me')
        self.assertGreater(cached['logicalBytes'],0)
        removed=self.engine.delete_game_version('1.12.5')
        self.assertTrue(removed['removed'])
        self.assertFalse((self.engine.games.root/'macos-1.12.5').exists())
        self.assertTrue((profile/'GameData/Squad/stock.cfg').is_file())
        self.assertTrue((source/'GameData/OriginalMod/value.cfg').is_file())
        self.assertFalse(self.engine.delete_game_version('1.12.5')['removed'])
        self.assertFalse(next(v for v in self.engine.game_versions()['versions'] if v['version']=='1.12.5')['ready'])

    def test_delete_version_rejects_traversal_symlinks_and_unowned_folders(self):
        source=game(self.root/'source')
        for version in ('../source','1.12.5/../../source',None):
            with self.assertRaises(ManagerError):self.engine.delete_game_version(version)
        destination=self.engine.games.root/'macos-1.12.5'
        destination.symlink_to(source,target_is_directory=True)
        with self.assertRaises(ManagerError):self.engine.delete_game_version('1.12.5')
        destination.unlink();game(destination)
        with self.assertRaises(ManagerError):self.engine.delete_game_version('1.12.5')
        self.assertTrue(source.exists());self.assertTrue(destination.exists())

    def test_delete_version_requires_idle_cross_server_operation_lock(self):
        from kerbal.files import operation_lock
        with operation_lock(self.engine.home):
            with self.assertRaises(ManagerError):self.engine.delete_game_version('1.12.5')
        self.engine.store.put('job','active',{'status':'running'})
        with self.assertRaises(ManagerError):self.engine.delete_game_version('1.12.5')

    def test_delete_version_protects_direct_registered_profile_and_external_symlink(self):
        base=game(self.engine.games.root/'macos-1.12.5')
        (base/'.vector-base.json').write_text(json.dumps({'version':'1.12.5'}))
        record=self.engine.register(str(base))
        with self.assertRaises(ManagerError):self.engine.delete_game_version('1.12.5')
        self.engine.store.put('profile',record['id'],{**record,'archived':True})
        with self.assertRaises(ManagerError):self.engine.delete_game_version('1.12.5')
        self.engine.store.put('profile',record['id'],{**record,'path':str(self.root/'elsewhere')})
        outside=self.root/'keep.txt';outside.write_text('keep')
        (base/'external').symlink_to(outside)
        self.engine.delete_game_version('1.12.5')
        self.assertEqual(outside.read_text(),'keep')

    def test_replayed_version_deletion_does_not_remove_a_new_cached_copy(self):
        base=game(self.engine.games.root/'macos-1.12.5')
        marker=base/'.vector-base.json';marker.write_text(json.dumps({'version':'1.12.5'}))
        result=self.engine.delete_game_version('1.12.5','fixture-delete-123456')
        self.assertTrue(result['removed'])
        game(base);marker.write_text(json.dumps({'version':'1.12.5'}))
        self.assertEqual(self.engine.delete_game_version('1.12.5','fixture-delete-123456'),result)
        self.assertTrue(base.exists())
        with self.assertRaises(ManagerError):self.engine.delete_game_version('1.11.2','fixture-delete-123456')

    def test_incomplete_owned_cache_stays_visible_and_can_be_deleted(self):
        base=game(self.engine.games.root/'macos-1.12.5')
        (base/'.vector-base.json').write_text(json.dumps({'version':'1.12.5'}))
        (base/'buildID.txt').unlink()
        cached=next(v for v in self.engine.game_versions()['versions'] if v['version']=='1.12.5')
        self.assertTrue(cached['cached']);self.assertTrue(cached['incomplete']);self.assertFalse(cached['ready'])
        self.assertTrue(self.engine.delete_game_version('1.12.5')['removed'])
        self.assertFalse(base.exists())

    def test_pending_deletion_can_finish_after_ownership_marker_is_removed(self):
        base=game(self.engine.games.root/'macos-1.12.5')
        marker=base/'.vector-base.json';marker.write_text(json.dumps({'version':'1.12.5'}))
        with patch.object(Path,'rmdir',side_effect=OSError('Injected interruption at final removal')):
            with self.assertRaises(OSError):self.engine.delete_game_version('1.12.5','interrupted-delete-1234')
        self.assertFalse(marker.exists())
        cached=next(v for v in self.engine.game_versions()['versions'] if v['version']=='1.12.5')
        self.assertTrue(cached['cached']);self.assertTrue(cached['incomplete'])
        self.assertTrue(self.engine.delete_game_version('1.12.5','retry-delete-123456')['removed'])
        self.assertFalse(base.exists())

    def fake_download(self, version='1.12.5'):
        def download(item, destination, report, cancelled, job_id):
            destination.rmdir()
            game(destination)
            (destination/'readme.txt').write_text('Version '+version+'\n')
            executable = destination/'KSP.app/Contents/MacOS/KSP'
            executable.parent.mkdir(parents=True); executable.write_text('fixture only')
        return download

    def test_missing_version_downloads_once_then_reuses_the_base(self):
        one = self.engine.draft_profile('Downloaded')
        with patch.object(self.engine.games, 'download', side_effect=self.fake_download()) as download:
            first = self.wait(self.engine.prepare_game_profile(one['id'], '1.12.5'))
            self.assertEqual(first['status'], 'succeeded', first.get('message'))
            two = self.engine.draft_profile('Another')
            second = self.wait(self.engine.prepare_game_profile(two['id'], '1.12.5'))
            self.assertEqual(second['status'], 'succeeded', second.get('message'))
            self.assertEqual(download.call_count, 1)
        self.assertEqual(self.engine.profile(two['id'])['version'], '1.12.5')

    def test_wrong_download_version_cannot_replace_the_draft(self):
        draft = self.engine.draft_profile('Keep me')
        with patch.object(self.engine.games, 'download', side_effect=self.fake_download('1.11.2')):
            result = self.wait(self.engine.prepare_game_profile(draft['id'], '1.12.5'))
        self.assertEqual(result['status'], 'failed')
        self.assertTrue(self.engine.profile_record(draft['id'])['draft'])
        self.assertFalse((self.engine.home/'profiles'/draft['id']).exists())
        self.assertFalse((self.engine.games.root/'macos-1.12.5').exists())

    def test_version_changes_create_an_alternate_and_preserve_existing_profile(self):
        self.engine.add_game_source(str(game(self.root/'source')))
        draft = self.engine.draft_profile('Original')
        configured = self.wait(self.engine.prepare_game_profile(draft['id'], '1.12.5'))['result']
        result = self.wait(self.engine.prepare_game_profile(configured['id'], '1.12.5', 'Alternate'))
        self.assertEqual(result['status'], 'succeeded')
        self.assertNotEqual(result['result']['id'], configured['id'])
        self.assertEqual(self.engine.profile_record(configured['id']), configured)

    def test_steam_auth_is_ephemeral_and_never_written_into_job_records(self):
        draft = self.engine.draft_profile('Auth')
        def work(report, cancelled, job):
            self.engine.games.set_auth(job['id'], {'qrSvg':qr_svg(['██  ██', '  ██  '])})
            report('Sign in with the Steam mobile app')
            return None
        job = self.engine.start('Auth fixture', draft['id'], work)
        self.wait(job)
        self.assertIn('steamAuth', self.engine.get_job(job['id']))
        self.assertNotIn('steamAuth', self.engine.store.get('job',job['id']))
        self.engine.games.set_auth(job['id'])
        self.assertNotIn('steamAuth', self.engine.get_job(job['id']))
        self.assertNotIn('qrSvg', self.engine.store.file.read_bytes().decode(errors='ignore'))

    def test_invalid_version_and_modified_cached_base_are_rejected(self):
        with self.assertRaises(ManagerError):
            self.engine.games.prepare('../other', lambda _:None, lambda:False, 'id')
        cached = game(self.engine.games.root/'macos-1.12.5')
        (cached/'.vector-base.json').write_text(json.dumps({'version':'1.11.2'}))
        with self.assertRaises(ManagerError):
            self.engine.games.prepare('1.12.5', lambda _:None, lambda:False, 'id')

    def test_qr_image_contains_only_generated_geometry(self):
        image = qr_svg(['██  ██','  ██  '])
        self.assertIn('aria-label="Steam sign-in QR code"', image)
        self.assertNotIn('<script', image)
        self.assertNotIn('https:', image)

    def test_cancel_waiting_for_steam_clears_auth_without_starting_a_helper(self):
        library=self.engine.games
        with self.assertRaisesRegex(ManagerError,'cancelled'):
            library.download(library.catalog['versions'][0],self.root/'download',lambda _:None,lambda:True,'cancel-job')
        self.assertFalse(library.auth_for('cancel-job'))

    def test_setup_retries_reuse_operation_and_reject_key_reuse_for_another_request(self):
        source=game(self.root/'source');self.engine.add_game_source(str(source))
        draft=self.engine.draft_profile('Retry')
        first=self.engine.prepare_game_profile(draft['id'],'1.12.5','Retry',request_id='fixture-operation-123')
        done=self.wait(first);self.assertEqual(done['status'],'succeeded')
        duplicate=self.engine.prepare_game_profile(draft['id'],'1.12.5','Retry',request_id='fixture-operation-123')
        self.assertEqual(duplicate['id'],first['id']);self.assertEqual(len(self.engine.store.all('profile')),1)
        with self.assertRaisesRegex(ManagerError,'another request'):
            self.engine.prepare_game_profile(draft['id'],'1.11.2','Retry',request_id='fixture-operation-123')

    def test_sign_in_route_rejects_credentials_and_stale_prompts(self):
        import queue
        library=self.engine.games
        library.inputs['job']=queue.Queue()
        library.set_auth('job',{'phase':'method','inputId':'current'})
        with self.assertRaisesRegex(ManagerError,'never accepts'):
            library.submit_auth('job',{'inputId':'current','method':'account','username':'fixture','password':'fixture-only'})
        with self.assertRaises(ManagerError):
            library.submit_auth('job',{'inputId':'stale','method':'qr'})
        library.submit_auth('job',{'inputId':'current','method':'steam'})
        self.assertEqual(library.inputs['job'].get_nowait(),{'method':'steam'})

    def test_steam_client_handoff_uses_local_files_without_a_download_helper(self):
        source=game(self.root/'source')
        self.engine.add_game_source(str(source))
        library=self.engine.games
        item=next(item for item in library.catalog['versions'] if item['version']=='1.12.5')
        with patch.object(library,'wait_for_input',return_value={'method':'steam'}):
            result=library.download(item,self.root/'download',lambda _:None,lambda:False,'steam-client')
        self.assertTrue((result/'GameData/Squad/stock.cfg').is_file())
        self.assertFalse((result/'GameData/OriginalMod').exists())
        self.assertFalse(library.auth_for('steam-client'))
        self.assertFalse(library.helper.exists())

    def test_preparing_a_missing_version_does_not_run_a_login_helper_or_read_saved_login(self):
        library=self.engine.games
        library.helper.parent.mkdir(parents=True)
        library.helper.write_text('not an executable; this must never be launched')
        library.session_home.mkdir()
        saved=library.session_home/'user.json';saved.write_text('{"username":"fixture-account"}')
        with patch.object(library,'wait_for_steam_client',return_value=self.root/'finished') as client:
            result=library.download(library.catalog['versions'][0],self.root/'download',lambda _:None,lambda:False,'first-party')
        self.assertEqual(result,self.root/'finished');client.assert_called_once()
        self.assertEqual(saved.read_text(),'{"username":"fixture-account"}')

    def test_discovery_waits_for_steam_to_finish_installing(self):
        home=self.root/'user';steam=home/'Library/Application Support/Steam/steamapps'
        source=game(steam/'common/Kerbal Space Program')
        manifest=steam/'appmanifest_220200.acf'
        manifest.write_text('"installdir" "Kerbal Space Program" "StateFlags" "1026"')
        self.assertFalse(any(item['path']==str(source) for item in discover_games(home,known=[source])))
        manifest.write_text('"installdir" "Kerbal Space Program" "StateFlags" "4"')
        self.assertTrue(any(item['path']==str(source) for item in discover_games(home,known=[source])))


if __name__ == '__main__':
    unittest.main()
