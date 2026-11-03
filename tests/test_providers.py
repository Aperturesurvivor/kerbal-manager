from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from kerbal.assistant import Assistant, NoRedirect
from kerbal.engine import Engine
from kerbal.files import ManagerError
from kerbal.providers import PROVIDERS, custom_endpoint, encode, decode, messages
from test_manager import game, metadata


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.engine = Engine(home=self.root/'manager',catalog_file=metadata(self.root),discover=False)
        folder=game(self.engine.home/'profiles/one')
        self.engine.store.put('profile','one',{'id':'one','name':'One','path':str(folder),'version':'1.12.5','managed':True})
        self.assistant=Assistant(self.engine)

    def tearDown(self): self.temp.cleanup()

    def save(self, provider, key='fixture-only-private-key', **extra):
        return self.assistant.save_configuration({'provider':provider,'model':'vendor/test-model' if provider=='openrouter' else 'test-model','key':key,**extra})

    def test_answer_only_adapters_omit_empty_tool_declarations(self):
        payload={'model':'test-model','instructions':'Answer now','input':[{'role':'user','content':'Summarize'}],'tools':[],'max_output_tokens':100}
        for protocol in ('chat','anthropic'):
            with self.subTest(protocol=protocol):self.assertNotIn('tools',encode(payload,protocol))

    def test_all_presets_complete_real_adapter_tool_roundtrip_without_network(self):
        for provider, (_, endpoint, protocol, _, _) in PROVIDERS.items():
            if protocol=='subscription':continue
            with self.subTest(provider=provider):
                self.save(provider,**({'baseUrl':'http://127.0.0.1:9999/v1'} if provider=='custom' else {}))
                requests=[]
                def wire(request,timeout):
                    body=json.loads(request.data);requests.append(body)
                    self.assertEqual(request.full_url,endpoint or 'http://127.0.0.1:9999/v1/chat/completions')
                    if protocol=='anthropic':
                        self.assertEqual(request.get_header('X-api-key'),'fixture-only-private-key')
                        content=[{'type':'tool_use','id':'read-one','name':'inspect_mod','input':{'id':'Waterfall'}}] if len(requests)==1 else [{'type':'text','text':'Try **Waterfall Core**.'}]
                        response={'content':content}
                    elif protocol=='chat':
                        message={'content':None,'reasoning_content':'private reasoning','tool_calls':[{'id':'read-one','type':'function','function':{'name':'inspect_mod','arguments':'{"id":"Waterfall"}'},'extra_content':{'google':{'thought_signature':'signature'}}}]} if len(requests)==1 else {'content':'Try **Waterfall Core**.'}
                        response={'choices':[{'message':message}]}
                    else:
                        output=[{'type':'function_call','call_id':'read-one','name':'inspect_mod','arguments':'{"id":"Waterfall"}'}] if len(requests)==1 else [{'type':'message','content':[{'type':'output_text','text':'Try **Waterfall Core**.'}]}]
                        response={'output':output}
                    return BytesIO(json.dumps(response).encode())
                with patch('kerbal.assistant.urlopen',side_effect=wire):
                    result=self.assistant.run('one',[{'role':'user','text':'What is Waterfall?'}])
                self.assertEqual(result['text'],'Try **Waterfall Core**.')
                self.assertEqual(result['modReferences'][0]['id'],'Waterfall')
                self.assertEqual(len(requests),2)
                follow=requests[1]
                if protocol=='chat':
                    self.assertEqual(follow['messages'][-1]['tool_call_id'],'read-one')
                    self.assertEqual(follow['messages'][-2]['reasoning_content'],'private reasoning')
                    self.assertEqual(follow['messages'][-2]['tool_calls'][0]['extra_content']['google']['thought_signature'],'signature')
                    self.assertNotIn('reasoning',follow)
                elif protocol=='anthropic': self.assertEqual(follow['messages'][-1]['content'][0]['tool_use_id'],'read-one')
                self.assertFalse(self.engine.store.all('job'))

    def test_keys_survive_switches_but_never_return_to_browser(self):
        self.save('anthropic');self.save('xai','fixture-only-grok-key')
        self.save('anthropic','')
        self.assertEqual(self.assistant.configuration()['key'],'fixture-only-private-key')
        status=self.assistant.status()
        self.assertEqual(len(status['providers']),13)
        self.assertEqual(status['connections']['xai']['keySource'],'saved')
        self.assertNotIn('fixture-only',json.dumps(status))
        self.assertEqual((self.engine.home/'assistant.env').stat().st_mode&0o777,0o600)

    def test_custom_endpoint_credentials_bound_to_saved_destination(self):
        self.save('custom',baseUrl='https://models.example/v1')
        with self.assertRaises(ManagerError):self.save('custom','',baseUrl='https://different.example/v1')
        self.assertEqual(self.assistant.configuration()['url'],'https://models.example/v1/chat/completions')
        self.assertTrue(self.save('custom','',baseUrl='http://localhost:11434/v1')['configured'])
        self.assertEqual(self.assistant.configuration()['key'],'')
        for url in ('http://example.com/v1','file:///tmp/test','https://user:pass@example.com','https://example.com?key=secret','https://example.com/#test','https://example.com:bad/v1'):
            with self.subTest(url=url),self.assertRaises(ManagerError):custom_endpoint(url)

    def test_redirects_cannot_forward_credentials(self):
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,'',{},'https://elsewhere.example'))

    def test_anthropic_parallel_tool_results_are_one_user_turn(self):
        history=[{'role':'user','content':'Hello'},{'type':'provider_message','message':{'role':'assistant','content':[]}},*({'type':'function_call_output','call_id':str(i),'output':'{}'} for i in range(2))]
        wire=messages(history,'anthropic')
        self.assertEqual(len(wire),3);self.assertEqual(len(wire[-1]['content']),2)

    def test_malformed_responses_fail_without_raw_provider_body(self):
        for protocol in ('chat','anthropic'):
            with self.subTest(protocol=protocol),self.assertRaises(ManagerError):decode({'secret':'must not surface'},protocol)
