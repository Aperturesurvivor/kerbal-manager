from pathlib import Path
import tempfile
import unittest
import json
import threading
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from unittest.mock import patch
from kerbal.engine import Engine
from kerbal.files import ManagerError, operation_lock
from kerbal.studio.service import StudioService
from test_manager import game, metadata
from test_studio_craft import SOURCE
from kerbal.server import make_server


class ServiceTests(unittest.TestCase):
    def fixture(self,root):
        source=game(root/'source');(source/'Ships/VAB').mkdir(parents=True)
        (source/'Ships/VAB/Original.craft').write_bytes(SOURCE)
        engine=Engine(home=root/'manager',catalog_file=metadata(root),discover=False)
        p=engine.register(source);service=StudioService(engine)
        return engine,p,service

    def managed_fixture(self,root):
        engine,source,service=self.fixture(root);identifier='ownedstudio'
        profile=dict(source,id=identifier,path=str(engine.home/'profiles'/identifier),managed=True)
        game(Path(profile['path']));folder=Path(profile['path'])/'Ships/VAB';folder.mkdir(parents=True)
        (folder/'Original.craft').write_bytes(SOURCE);engine.store.put('profile',identifier,profile)
        listing=service.ships(identifier);d=service.open(identifier,listing['ships'][0]['id'])
        return engine,profile,service,d,listing['destinations'][0]['id']

    def test_draft_persists_undoes_and_exports_without_touching_source(self):
        with tempfile.TemporaryDirectory() as temp:
            engine,p,service=self.fixture(Path(temp));ship=service.ships(p['id'])['ships'][0]
            d=service.open(p['id'],ship['id']);revision=d['revision']
            d=service.command(p['id'],d['id'],revision,{'type':'rename','name':'Edited'})
            self.assertIn(b'ship = Edited',service.export(p['id'],d['id'],d['revision']))
            d=service.command(p['id'],d['id'],d['revision'],{'type':'undo'})
            self.assertEqual(service.export(p['id'],d['id'],d['revision']),SOURCE)
            fresh=StudioService(engine);self.assertEqual(fresh.draft(p['id'],d['id'])['craft']['name'],'Original')
            self.assertEqual((Path(p['path'])/'Ships/VAB/Original.craft').read_bytes(),SOURCE)
            with self.assertRaises(ManagerError):service.command(p['id'],d['id'],revision,{'type':'rename','name':'stale'})

    def test_unmanaged_profile_can_export_but_not_publish(self):
        with tempfile.TemporaryDirectory() as temp:
            engine,p,service=self.fixture(Path(temp));d=service.new(p['id'],'VAB')
            self.assertFalse(d['canSave'])
            destination=service.ships(p['id'])['destinations'][0]['id']
            with self.assertRaises(ManagerError):service.save(p['id'],d['id'],d['revision'],destination,'Test')
            with self.assertRaises(ManagerError):service.draft('wrong-profile',d['id'])

    def test_publish_isolated_copy_preserves_prior_revision_and_rejects_conflicts(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);engine,source,service=self.fixture(root)
            identifier='studiofixture';profile=dict(source,id=identifier,path=str(engine.home/'profiles'/identifier),managed=True)
            game(Path(profile['path']));(Path(profile['path'])/'Ships/VAB').mkdir(parents=True)
            engine.store.put('profile',identifier,profile)
            d=service.new(identifier,'VAB');destination=service.ships(identifier)['destinations'][0]['id']
            # Empty drafts cannot be published as pretend spacecraft.
            with self.assertRaises(ManagerError):service.save(identifier,d['id'],d['revision'],destination,'Empty')
            original=Path(profile['path'])/'Ships/VAB/Source.craft';original.write_bytes(SOURCE)
            d=service.open(identifier,service.ships(identifier)['ships'][0]['id'])
            with patch('kerbal.files.running_in',return_value=[]):
                saved=service.save(identifier,d['id'],d['revision'],destination,'Copy')
                target=Path(profile['path'])/'Ships/VAB/Copy.craft';self.assertEqual(target.read_bytes(),SOURCE)
                with self.assertRaises(ManagerError):service.save(identifier,d['id'],d['revision'],destination,'Copy')
                d=service.command(identifier,d['id'],d['revision'],{'type':'rename','name':'Second'})
                updated=service.save(identifier,d['id'],d['revision'],destination,'Copy',saved['digest'])
                self.assertTrue(list((engine.home/'studio/revisions').rglob('*.craft')))
                self.assertIn(b'Second',target.read_bytes())
                original.write_bytes(SOURCE+b'// changed')
                with self.assertRaises(ManagerError):service.save(identifier,d['id'],d['revision'],destination,'Other')
                for filename in ('../Escape','/tmp/escape','a/b','..'):
                    with self.assertRaises(ManagerError):service.save(identifier,d['id'],d['revision'],destination,filename)

    def test_studio_http_uses_existing_identity_csrf_and_profile_bound_ids(self):
        with tempfile.TemporaryDirectory() as temp:
            engine,p,service=self.fixture(Path(temp));server=make_server(engine,0,('test.ts.net','owner@test'))
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base='http://127.0.0.1:'+str(server.server_port)
            try:
                token=json.load(urlopen(base+'/api/bootstrap'))['csrf']
                with urlopen(base+'/kerbal/api/studio/ships?profile='+p['id']) as r:listing=json.load(r)
                self.assertEqual(len(listing['ships']),1)
                payload=json.dumps({'profile':p['id'],'ship':listing['ships'][0]['id']}).encode()
                with self.assertRaises(HTTPError) as denied:urlopen(Request(base+'/api/studio/open',data=payload,headers={'Content-Type':'application/json'}))
                self.assertEqual(denied.exception.code,403);denied.exception.close()
                with urlopen(Request(base+'/kerbal/api/studio/open',data=payload,headers={'Content-Type':'application/json','X-Kerbal-CSRF':token})) as r:d=json.load(r)
                self.assertEqual(d['craft']['name'],'Original')
                with urlopen(base+'/api/studio/export?profile='+p['id']+'&draft='+d['id']+'&revision=0') as r:
                    self.assertEqual(r.read(),SOURCE);self.assertIn('attachment',r.headers['Content-Disposition'])
            finally:server.shutdown();server.server_close();thread.join()

    def test_running_recovery_and_both_operation_locks_block_publication(self):
        with tempfile.TemporaryDirectory() as temp:
            engine,p,service,d,destination=self.managed_fixture(Path(temp))
            args=(p['id'],d['id'],d['revision'],destination,'Blocked')
            with patch('kerbal.engine.running_in',return_value=['game']):
                with self.assertRaises(ManagerError):service.save(*args)
            p['needsRecovery']=True;engine.store.put('profile',p['id'],p)
            with self.assertRaises(ManagerError):service.save(*args)
            p['needsRecovery']=False;engine.store.put('profile',p['id'],p)
            engine.job_lock.acquire()
            try:
                with self.assertRaises(ManagerError):service.save(*args)
            finally:engine.job_lock.release()
            with operation_lock(engine.home):
                with self.assertRaises(ManagerError):service.save(*args)
            self.assertFalse((Path(p['path'])/'Ships/VAB/Blocked.craft').exists())

    def test_failed_publish_and_changed_parts_preserve_original_and_draft(self):
        with tempfile.TemporaryDirectory() as temp:
            engine,p,service,d,destination=self.managed_fixture(Path(temp))
            args=(p['id'],d['id'],d['revision'],destination,'Copy')
            with patch('kerbal.studio.service.os.link',side_effect=OSError('simulated publication failure')):
                with self.assertRaises(OSError):service.save(*args)
            self.assertEqual(service.export(p['id'],d['id'],d['revision']),SOURCE)
            self.assertEqual((Path(p['path'])/'Ships/VAB/Original.craft').read_bytes(),SOURCE)
            (Path(p['path'])/'GameData/added.cfg').write_text('// new part state')
            with self.assertRaises(ManagerError):service.save(*args)

    def test_symlinked_destinations_and_cross_profile_draft_ids_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);engine,p,service,d,destination=self.managed_fixture(root)
            folder=Path(p['path'])/'Ships/SPH';folder.symlink_to(root/'source/Ships/VAB')
            self.assertEqual(len(service.ships(p['id'])['destinations']),1+2) # VAB plus the fixture save's VAB/SPH.
            with self.assertRaises(ManagerError):service.draft(engine.register(root/'source')['id'],d['id'])


if __name__=='__main__':unittest.main()
