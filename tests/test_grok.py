"""Subscription lifecycle and host-boundary checks, with no account credentials."""
from concurrent.futures import Future
import json
from pathlib import Path
import tempfile
import time
import os
import unittest
from unittest.mock import patch
import uuid

from kerbal.assistant import Assistant, TOOLS
from kerbal.engine import Engine
from kerbal.files import ManagerError
from kerbal.grok import ACP, CONFIG, PROFILE, GrokSubscription, auth_url, decode_reply
from test_manager import metadata


class Client:
    instances=[]
    def __init__(self, executable, home):
        self.calls=[];self.closed=False;self.text=[];self.login=Future();self.__class__.instances.append(self)
    def initialize(self):
        return {'_meta':{'agentVersion':'1.0.41','defaultAuthMethodId':'cached_token',
            'modelState':{'availableModels':[{'modelId':'grok-4.6'}]}}}
    def send(self, method, params):
        self.calls.append((method,params))
        if method=='authenticate':return self.login
        result=Future();result.set_result({});return result
    def call(self, method, params=None, **kwargs):
        self.calls.append((method,params))
        if kwargs.get('cancelled',lambda:False)():raise ManagerError('Cancelled')
        if method=='_x.ai/auth/info':return {'methodId':'grok.com','email':'fixture@example.test','token':'never-return-this'}
        if method=='_x.ai/auth/check_subscription':return {'authenticated':True,'meta':{'private':'not-exported'}}
        if method=='session/new':return {'sessionId':'fixture-session'}
        if method=='session/prompt':
            self.text=['{"text":"Hello.","tool":null}'];return {'stopReason':'end_turn'}
        return {}
    def close(self):self.closed=True


class GrokTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.engine=Engine(home=self.root/'manager',catalog_file=metadata(self.root),discover=False)
        Client.instances=[];self.grok=GrokSubscription(self.engine,client=Client)
        self.executable=patch.object(GrokSubscription,'executable',return_value='/fixture/grok');self.executable.start()
    def tearDown(self):self.executable.stop();self.temp.cleanup()
    def connected(self):
        self.engine.store.put('ai-connection','grok',{'status':'connected','models':['grok-4.6'],'email':'fixture@example.test'})
    def finish(self,identifier):
        deadline=time.monotonic()+2
        while time.monotonic()<deadline and self.grok.status()['status'] in ('starting','waiting'):time.sleep(.02)
        self.assertEqual(self.grok.status().get('requestId'),identifier)

    def test_connect_is_idempotent_and_exports_only_safe_account_metadata(self):
        identifier=str(uuid.uuid4());self.grok.connect({'requestId':identifier})
        deadline=time.monotonic()+2
        while not Client.instances and time.monotonic()<deadline:time.sleep(.01)
        self.grok.connect({'requestId':identifier});self.assertEqual(len(Client.instances),1)
        Client.instances[0].login.set_result({});self.finish(identifier)
        state=self.grok.status();self.assertEqual(state['status'],'connected')
        self.assertEqual(state['models'],['grok-4.6']);self.assertEqual(state['email'],'fixture@example.test')
        self.assertNotIn('never-return',json.dumps(state));self.assertNotIn('private',json.dumps(self.grok.state()))
        self.assertEqual(self.grok.home.stat().st_mode&0o777,0o700)

    def test_cancel_is_bound_to_attempt_and_releases_cross_process_lease(self):
        identifier=str(uuid.uuid4());self.grok.connect({'requestId':identifier})
        with self.assertRaises(ManagerError):
            with GrokSubscription(self.engine).lease():pass
        self.grok.cancel({'requestId':str(uuid.uuid4())});self.assertFalse(self.grok.state().get('cancelRequested'))
        self.grok.cancel({'requestId':identifier});self.finish(identifier)
        self.assertEqual(self.grok.status()['status'],'disconnected')
        with self.grok.lease():pass
        self.assertTrue(Client.instances[0].closed)

    def test_expired_callback_is_not_offered_and_retry_uses_a_fresh_attempt(self):
        identifier=str(uuid.uuid4())
        self.engine.store.put('ai-connection','grok',{'status':'waiting','requestId':identifier,'pid':os.getpid(),'started':time.time()-700,'expiresAt':time.time()-1})
        self.engine.store.put('ai-signin','grok-'+identifier,{'accepted':True})
        self.grok.current={'requestId':identifier,'url':'https://auth.x.ai/oauth2/authorize?state=old'}
        state=self.grok.status();self.assertEqual(state['status'],'expired');self.assertNotIn('authUrl',state)
        self.grok.connect({'requestId':identifier});self.assertEqual(Client.instances,[])
        retry=str(uuid.uuid4());self.grok.connect({'requestId':retry})
        self.assertGreater(self.grok.status()['expiresAt'],time.time())
        self.grok.cancel({'requestId':retry});self.finish(retry)

    def test_expiry_closes_client_and_releases_callback_lease(self):
        identifier=str(uuid.uuid4())
        with patch('kerbal.grok.AUTH_WINDOW',.05):
            self.grok.connect({'requestId':identifier})
            deadline=time.monotonic()+2
            while time.monotonic()<deadline and self.grok.state().get('status')!='expired':time.sleep(.02)
        self.assertEqual(self.grok.state()['status'],'expired')
        self.assertIn('old browser page',self.grok.state()['message'])
        with self.grok.lease():pass
        self.assertTrue(Client.instances[0].closed)

    def test_client_errors_do_not_escape_authentication_to_logs_or_browser(self):
        identifier=str(uuid.uuid4());self.grok.connect({'requestId':identifier})
        deadline=time.monotonic()+2
        while not Client.instances and time.monotonic()<deadline:time.sleep(.01)
        Client.instances[0].login.set_exception(ValueError('private-token-and-path'))
        self.finish(identifier)
        self.assertNotIn('private-token',json.dumps(self.grok.status()))

    def test_provider_urls_reject_host_confusion_and_credentials(self):
        self.assertEqual(auth_url('https://auth.x.ai/oauth/authorize?state=example'),'https://auth.x.ai/oauth/authorize?state=example')
        for value in ('http://auth.x.ai','https://auth.x.ai.evil.test','https://grok.com@evil.test','https://user:secret@auth.x.ai','https://auth.x.ai:444/a','javascript:alert(1)',None):
            self.assertIsNone(auth_url(value))

    def test_private_home_refuses_symlink_and_user_configuration(self):
        other=self.root/'other';other.mkdir();self.grok.home.symlink_to(other)
        with self.assertRaises(ManagerError):self.grok.private_home()
        self.grok.home.unlink();self.grok.private_home();(self.grok.home/'config.toml').write_text('[mcp_servers.test]\ncommand="unsafe"\n')
        with self.assertRaises(ManagerError):self.grok.private_home()

    def test_client_housekeeping_and_oidc_preferences_allow_reconnect(self):
        self.grok.private_home();config=self.grok.home/'config.toml'
        config.write_text('[marketplace]\ndefault_skills_installs_purged = true\n[grok_com_config]\npreferred_method = "oidc"\n')
        self.assertEqual(self.grok.private_home(),self.grok.home)
        config.write_text('[grok_com_config]\npreferred_method = "api_key"\n')
        with self.assertRaises(ManagerError):self.grok.private_home()

    def test_official_marketplace_metadata_is_removed_without_changing_auth_files(self):
        self.grok.private_home();config=self.grok.home/'config.toml';auth=self.grok.home/'auth.json';auth.write_text('fixture-private-token')
        config.write_text('[marketplace]\ndefault_skills_installs_purged = true\nofficial_marketplace_auto_installed = true\n[[marketplace.sources]]\nname = "xAI Official"\ngit = "https://github.com/xai-org/plugin-marketplace.git"\n')
        self.grok.private_home()
        self.assertIn('sources = []',config.read_text());self.assertNotIn('github.com',config.read_text())
        self.assertEqual(auth.read_text(),'fixture-private-token')

    def test_subscription_save_keeps_api_connections_and_never_stores_fake_key(self):
        assistant=Assistant(self.engine);assistant.grok=self.grok
        assistant.save_configuration({'provider':'xai','model':'grok-test','key':'fixture-only-api-secret'})
        with self.assertRaises(ManagerError):assistant.save_configuration({'provider':'grok-subscription','model':'grok-4.6','key':''})
        self.connected()
        status=assistant.save_configuration({'provider':'grok-subscription','model':'grok-4.6','key':''})
        self.assertTrue(status['configured']);self.assertEqual(status['keySource'],'subscription')
        self.assertNotIn('fixture-only',json.dumps(status));self.assertNotIn('GROK_SUBSCRIPTION_API_KEY',(self.engine.home/'assistant.env').read_text())
        self.assertEqual(assistant.configuration('xai')['key'],'fixture-only-api-secret')
        for model,key in [('unknown-model',''),('grok-4.6','fixture-only-api-secret')]:
            with self.assertRaises(ManagerError):assistant.save_configuration({'provider':'grok-subscription','model':model,'key':key})
        self.grok.disconnect({});self.assertFalse(assistant.status()['configured'])

    def test_inference_has_no_native_tools_and_uses_only_vector_schema(self):
        self.connected();payload={'model':'grok-4.6','instructions':'Fixture host rules','input':[{'role':'user','content':'Hello'}],'tools':TOOLS}
        response=self.grok.request(payload,5)
        self.assertEqual(response['output'][0]['content'][0]['text'],'Hello.')
        client=Client.instances[-1];self.assertTrue(client.closed)
        session=next(params for method,params in client.calls if method=='session/new')
        self.assertEqual(session['mcpServers'],[])
        definition=session['_meta']['agentProfile']
        self.assertEqual([tool['id'] for tool in definition['toolConfig']['tools'] if tool['id'].split(':')[-1] not in definition['disallowedTools']],[])
        self.assertEqual(definition['toolConfig']['tools'],[{'id':'GrokBuild:ask_user_question'}])
        self.assertFalse(session['_meta']['agentProfile']['injectDefaultTools'])
        self.assertFalse(session['_meta']['agentProfile']['discoverSkills'])
        self.assertTrue(all('getBearerToken' not in method and 'getApiKey' not in method for method,_ in client.calls))
        self.assertNotIn('navigate',json.dumps(TOOLS))
        self.assertFalse(CONFIG['compat']['claude']['hooks'])

    def test_rejected_structured_tools_never_reach_host(self):
        output=decode_reply('{"text":"","tool":{"name":"installed_mods","arguments":"{}"}}',TOOLS)
        self.assertEqual(output['output'][0]['name'],'installed_mods')
        for value in ('{"text":"x","tool":{"name":"shell","arguments":"{}"}}','{"text":"x","tool":{"name":"installed_mods","arguments":"[]"}}','{"text":"x","tool":null,"extra":true}','not-json'):
            with self.assertRaises(ManagerError):decode_reply(value,TOOLS)

    def test_answer_only_phase_has_no_tool_schema_and_reports_safe_provider_stages(self):
        self.connected();stages=[]
        payload={'model':'grok-4.6','instructions':'Summarize verified results','input':[{'role':'user','content':'Summarize'}],'tools':[]}
        self.grok.request(payload,5,activity=stages.append)
        params=next(params for method,params in Client.instances[-1].calls if method=='session/prompt')
        self.assertEqual(params['_meta']['outputSchema']['properties']['tool'],{'type':'null'})
        self.assertEqual(stages,['connecting','authenticating','preparing','waiting'])

    def test_transport_drops_inherited_auth_and_denies_native_requests(self):
        # A real stdio child simulates a faulty provider requesting filesystem access.
        script=self.root/'client.py'
        script.write_text('''#!/usr/bin/env python3
import json,sys,os
for line in sys.stdin:
 value=json.loads(line)
 if value.get('method')=='initialize':
  print(json.dumps({'jsonrpc':'2.0','id':91,'method':'fs/read_text_file','params':{'path':'/private'}}),flush=True)
 elif value.get('id')==91:
  assert value['error']['code']==-32601
  assert 'XAI_API_KEY' not in os.environ and 'OPENAI_API_KEY' not in os.environ
  print(json.dumps({'jsonrpc':'2.0','id':1,'result':{'denied':True}}),flush=True)
''')
        script.chmod(0o700)
        with patch.dict('os.environ',{'XAI_API_KEY':'private-token','OPENAI_API_KEY':'other-token'}):
            client=ACP(str(script),self.root)
            try:self.assertTrue(client.initialize()['denied'])
            finally:client.close()


if __name__=='__main__':unittest.main()
