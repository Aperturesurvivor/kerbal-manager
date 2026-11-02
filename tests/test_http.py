import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from kerbal.server import make_server


class Artwork:
    def fetch(self, key):
        from kerbal.files import ManagerError
        if key != 'known': raise ManagerError('Unknown artwork')
        return b'fixture-raster', 'image/png'


class Fixture:
    media = Artwork()
    def bootstrap(self): return {'active': None, 'profiles': []}
    def switch(self, identifier): return {'active': identifier}
    def game_versions(self): return {'versions':[{'version':'1.12.5','ready':False,'downloadable':True}]}
    def prepare_game_profile(self, identifier, version, name=None, request_id=None):
        return {'profile':identifier,'gameVersion':version,'status':'queued'}


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.fixture=Fixture();self.fixture.home=Path(self.temp.name)
        self.server = make_server(self.fixture, 0, ('example.ts.net', 'owner@example.com'))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = 'http://127.0.0.1:' + str(self.server.server_port)
    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()
        self.temp.cleanup()
    def request(self, route, data=None, headers=None):
        req = Request(self.url + route, data=json.dumps(data).encode() if data is not None else None, headers=headers or {})
        try:
            with urlopen(req) as response: return response.status, response.read(), response.headers
        except HTTPError as error:
            try: return error.code, error.read(), error.headers
            finally: error.close()
    def test_prefix_and_assets_serve_without_private_files(self):
        for route in ['/kerbal/', '/kerbal/styles.css', '/kerbal/app.js', '/kerbal/workspace.js', '/kerbal/controls.js', '/kerbal/actions.js', '/kerbal-next/actions.js', '/kerbal/markdown.js', '/kerbal-next/markdown.js', '/kerbal/icon.svg', '/kerbal-prototype/', '/kerbal-next/']:
            code, _, headers = self.request(route)
            self.assertEqual(code, 200)
            self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
        for route in ['/kerbal/SPEC.md', '/kerbal/../kerbal/server.py', '/state.sqlite3']:
            self.assertEqual(self.request(route)[0], 404)

    def test_subscription_signin_requires_same_origin_csrf_and_status_exports_no_secrets(self):
        self.assertEqual(self.request('/api/assistant/grok/connect',{'requestId':'fixture'})[0],403)
        token=json.loads(self.request('/api/bootstrap')[1])['csrf']
        headers={'Origin':self.url,'X-Kerbal-CSRF':token,'Content-Type':'application/json'}
        with patch('kerbal.grok.GrokSubscription.connect',return_value={'status':'starting','requestId':'fixture'}) as connect:
            code,body,_=self.request('/kerbal-next/api/assistant/grok/connect',{'requestId':'fixture'},headers)
            self.assertEqual(code,200);self.assertEqual(json.loads(body)['status'],'starting')
            connect.assert_called_once_with({'requestId':'fixture'})
        code,body,_=self.request('/api/assistant/configuration')
        self.assertEqual(code,200);self.assertIn('grok-subscription',[p['id'] for p in json.loads(body)['providers']])
        self.assertNotIn('API_KEY',body.decode())
    def test_catalog_filters_reach_ckan_release_selection(self):
        from kerbal.catalog import Catalog
        from test_manager import metadata
        self.fixture.catalog = Catalog(metadata(self.fixture.home))
        self.fixture.profile_record = lambda identifier: {'version':'1.12.5'}
        code, body, _ = self.request('/kerbal-next/api/catalog-filters?profile=one')
        self.assertEqual(code, 200)
        self.assertIn('Parts Pack', json.loads(body)['categories'])
        code, body, _ = self.request('/api/catalog?profile=one&categories=Science&compatible=0')
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)['total'], 0)
        self.assertEqual(self.request('/api/catalog?profile=one&categories=invalid')[0], 400)

    def test_game_preparation_requires_authorized_same_origin_session(self):
        code,body,_=self.request('/api/game-versions')
        self.assertEqual(code,200)
        self.assertEqual(json.loads(body)['versions'][0]['version'],'1.12.5')
        payload={'profile':'draft','version':'1.12.5'}
        self.assertEqual(self.request('/api/game-profile',payload)[0],403)
        token=json.loads(self.request('/api/bootstrap')[1])['csrf']
        headers={'Content-Type':'application/json','X-Kerbal-CSRF':token,'Origin':self.url}
        code,body,_=self.request('/api/game-profile',payload,headers)
        self.assertEqual(code,202)
        self.assertEqual(json.loads(body)['gameVersion'],'1.12.5')
        headers['Origin']='https://attacker.test'
        self.assertEqual(self.request('/api/game-profile',payload,headers)[0],403)
    def test_delete_game_version_requires_csrf_and_accepts_only_a_version(self):
        self.fixture.delete_game_version=lambda version,request_id:{'version':version,'removed':True}
        payload={'version':'1.12.5','requestId':'fixture-delete-123456'}
        self.assertEqual(self.request('/api/game-version-delete',payload)[0],403)
        token=json.loads(self.request('/api/bootstrap')[1])['csrf']
        headers={'Content-Type':'application/json','X-Kerbal-CSRF':token,'Origin':self.url}
        code,body,_=self.request('/api/game-version-delete',payload,headers)
        self.assertEqual(code,200);self.assertTrue(json.loads(body)['removed'])
        self.assertEqual(self.request('/api/game-version-delete',{'version':'1.12.5','path':'/other'},headers)[0],400)
        headers['Origin']='https://attacker.test'
        self.assertEqual(self.request('/api/game-version-delete',payload,headers)[0],403)

    def test_steam_connection_rejects_credentials_and_requires_csrf(self):
        import queue
        from kerbal.games import GameLibrary
        self.fixture.games=GameLibrary(self.fixture.home,discover=False)
        self.fixture.games.inputs['job']=queue.Queue()
        self.fixture.games.set_auth('job',{'phase':'method','inputId':'prompt'})
        payload={'job':'job','inputId':'prompt','method':'steam'}
        self.assertEqual(self.request('/api/steam-auth',payload)[0],403)
        token=json.loads(self.request('/api/bootstrap')[1])['csrf']
        headers={'Content-Type':'application/json','X-Kerbal-CSRF':token,'Origin':self.url}
        code,body,response_headers=self.request('/api/steam-auth',{**payload,'password':'fixture-only'},headers)
        self.assertEqual(code,400);self.assertNotIn(b'fixture-only',body)
        code,body,response_headers=self.request('/api/steam-auth',payload,headers)
        self.assertEqual(code,200);self.assertEqual(json.loads(body),{'submitted':True})
        self.assertEqual(response_headers['Cache-Control'],'no-store')

    def test_artwork_is_same_origin_cacheable_and_unknown_keys_are_not_proxied(self):
        code, body, headers = self.request('/kerbal/api/media/known')
        self.assertEqual(code, 200)
        self.assertEqual(body, b'fixture-raster')
        self.assertEqual(headers['Content-Type'], 'image/png')
        self.assertIn('private', headers['Cache-Control'])
        self.assertEqual(self.request('/api/media/http%3A%2F%2Flocalhost')[0], 404)

    def test_host_and_tailnet_identity_are_required(self):
        self.assertEqual(self.request('/api/health', headers={'Host': 'attacker.test'})[0], 403)
        self.assertEqual(self.request('/api/health', headers={'Host': 'example.ts.net'})[0], 403)
        self.assertEqual(self.request('/api/health', headers={'Host': 'example.ts.net', 'Tailscale-User-Login': 'other@example.com'})[0], 403)
        self.assertEqual(self.request('/api/health', headers={'Host': 'example.ts.net', 'Tailscale-User-Login': 'owner@example.com'})[0], 200)
    def test_profile_switch_keeps_assistant_connection_metadata(self):
        token = json.loads(self.request('/api/bootstrap')[1])['csrf']
        code, body, _ = self.request('/api/active', {'profile':'test'}, {'Content-Type':'application/json','X-Kerbal-CSRF':token})
        self.assertEqual(code, 200)
        self.assertIn('assistant', json.loads(body))

    def test_csrf_and_origin_protect_mutations(self):
        token = json.loads(self.request('/api/bootstrap')[1])['csrf']
        headers = {'Content-Type': 'application/json'}
        self.assertEqual(self.request('/api/active', {'profile': 'test'}, headers)[0], 403)
        headers['X-Kerbal-CSRF'] = token
        headers['Origin'] = 'https://attacker.test'
        self.assertEqual(self.request('/api/active', {'profile': 'test'}, headers)[0], 403)
        headers['Origin'] = self.url
        self.assertEqual(self.request('/api/active', {'profile': 'test'}, headers)[0], 200)
        headers['Sec-Fetch-Site'] = 'cross-site'
        self.assertEqual(self.request('/api/active', {'profile': 'test'}, headers)[0], 403)

    def test_saved_connection_is_authorized_and_never_read_back(self):
        settings={'provider':'openrouter','model':'openai/gpt-6-luna','key':'fixture-only-private-key'}
        self.assertEqual(self.request('/api/assistant/configuration',settings,{'Content-Type':'application/json'})[0],403)
        self.assertFalse((self.fixture.home/'assistant.env').exists())
        token=json.loads(self.request('/api/bootstrap')[1])['csrf']
        headers={'Content-Type':'application/json','X-Kerbal-CSRF':token,'Origin':self.url}
        code,body,response_headers=self.request('/api/assistant/configuration',settings,headers)
        self.assertEqual(code,200);self.assertEqual(response_headers['Cache-Control'],'no-store')
        self.assertNotIn(settings['key'].encode(),body)
        self.assertEqual(json.loads(body)['provider'],'OpenRouter')
        bootstrap=self.request('/api/bootstrap')[1]
        self.assertNotIn(settings['key'].encode(),bootstrap)
        self.assertTrue(json.loads(bootstrap)['assistant']['configured'])
        self.assertEqual(self.request('/assistant.env')[0],404)
        headers['Origin'] = 'https://attacker.test'
        self.assertEqual(self.request('/api/assistant/configuration',{'remove':True},headers)[0],403)
        self.assertTrue((self.fixture.home/'assistant.env').exists())


if __name__ == '__main__': unittest.main()
