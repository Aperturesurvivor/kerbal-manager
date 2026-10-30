import json
import threading
import unittest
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


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.server = make_server(Fixture(), 0, ('example.ts.net', 'owner@example.com'))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = 'http://127.0.0.1:' + str(self.server.server_port)
    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()
    def request(self, route, data=None, headers=None):
        req = Request(self.url + route, data=json.dumps(data).encode() if data is not None else None, headers=headers or {})
        try:
            with urlopen(req) as response: return response.status, response.read(), response.headers
        except HTTPError as error:
            try: return error.code, error.read(), error.headers
            finally: error.close()
    def test_prefix_and_assets_serve_without_private_files(self):
        for route in ['/kerbal/', '/kerbal/styles.css', '/kerbal/app.js', '/kerbal/workspace.js', '/kerbal/icon.svg', '/kerbal-prototype/', '/kerbal-next/']:
            code, _, headers = self.request(route)
            self.assertEqual(code, 200)
            self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
        for route in ['/kerbal/SPEC.md', '/kerbal/../kerbal/server.py', '/state.sqlite3']:
            self.assertEqual(self.request(route)[0], 404)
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


if __name__ == '__main__': unittest.main()
