"""Real MCP -> HTTP -> registry/permission boundary without provider access."""
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from kerbal.engine import Engine
from kerbal.mcp import MCP
from kerbal.server import make_server
from test_manager import game, metadata
from test_permissions import FixtureCKAN


class MCPActionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.space=patch('kerbal.files.shutil.disk_usage',return_value=type('Usage',(),{'free':20*1024**3})());self.space.start()
        self.ckan=FixtureCKAN();self.engine=Engine(home=self.root/'state',catalog_file=metadata(self.root),ckan=self.ckan,discover=False);self.ckan.catalog=self.engine.catalog
        self.engine.store.put('profile','one',{'id':'one','name':'One','path':str(game(self.engine.home/'profiles/one')),'version':'1.12.5','managed':True})
        self.engine.store.put('chat-permission','one',{'mode':'full','revision':3})
        self.server=make_server(self.engine,0,('fixture.ts.net','fixture@example.test'))
        self.worker=threading.Thread(target=self.server.serve_forever,daemon=True);self.worker.start()

    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.worker.join()
        deadline=time.monotonic()+4
        while any(a['status'] in ('resolving','starting','applying') for a in self.engine.store.all('chat-action')) and time.monotonic()<deadline:time.sleep(.01)
        self.space.stop();self.temp.cleanup()

    def test_shared_read_tools_return_bounded_data_without_paths_or_provider_setup(self):
        client=MCP(port=self.server.server_port)
        result=client.call('vector_search_mods',{'profile':'one','query':'Waterfall','category':'All mods'})
        self.assertEqual(result['items'][0]['id'],'Waterfall')
        self.assertNotIn(str(self.root),json.dumps(result))
        self.assertEqual(self.engine.store.all('chat-action'),[])

    def test_profile_discovery_does_not_export_installation_paths_or_ai_configuration(self):
        result=MCP(port=self.server.server_port).call('vector_profiles',{})
        self.assertEqual(result['profiles'][0]['id'],'one')
        self.assertNotIn(str(self.root),json.dumps(result))
        self.assertNotIn('assistant',result)

    def test_external_proposal_is_idempotent_and_requires_ui_approval_even_with_full_chat_access(self):
        client=MCP(port=self.server.server_port)
        args={'profile':'one','id':'Waterfall','action':'install','version':None,'requestId':'mcp-external-request-001'}
        first=client.call('vector_queue_mod',args);again=client.call('vector_queue_mod',args)
        self.assertEqual(first['action']['id'],again['action']['id'])
        deadline=time.monotonic()+4
        while time.monotonic()<deadline:
            actions=client.call('vector_actions',{'profile':'one'})['actions']
            if actions and actions[0]['status'] not in ('resolving','starting'):break
            time.sleep(.02)
        self.assertEqual(len(actions),1)
        self.assertEqual(actions[0]['status'],'awaiting_approval')
        self.assertFalse(actions[0]['automatic'])
        self.assertEqual(actions[0]['origin'],'mcp')
        self.assertFalse(self.engine.installed_metadata(self.engine.profile('one')))
        self.assertFalse(any(job['label']=='Apply reviewed changes' for job in self.engine.store.all('job')))
        with self.assertRaises(ValueError):client.call('vector_queue_mod',{**args,'id':'ModuleManager'})

    def test_mcp_cannot_pass_authority_or_approve_its_own_request(self):
        client=MCP(port=self.server.server_port)
        for extra in ({'permission':'full'},{'approved':True},{'path':'/private'}):
            with self.assertRaises(ValueError):client.call('vector_queue_mod',{'profile':'one','id':'Waterfall','action':'install','version':None,'requestId':'external-invalid-001',**extra})
        with self.assertRaises(KeyError):client.call('vector_apply',{'profile':'one'})
        self.assertEqual(self.engine.store.all('chat-action'),[])

    def test_shared_controls_reject_an_empty_profile_instead_of_using_the_active_profile(self):
        self.engine.switch('one')
        client=MCP(port=self.server.server_port)
        for name in ('vector_installed_mods','vector_actions'):
            with self.assertRaises(ValueError):client.call(name,{'profile':''})


if __name__=='__main__':unittest.main()
