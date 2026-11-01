import base64
import hashlib
import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

from kerbal.catalog import Catalog
from kerbal.files import ManagerError
from kerbal.media import MediaLibrary, public_url, raster_type, MANIFEST
from test_manager import metadata

PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')


class MediaTests(unittest.TestCase):
    def fixture(self, root):
        url='https://raw.githubusercontent.com/example/mod/main/cover.png';key=hashlib.sha256(url.encode()).hexdigest()
        data={'projects':[{'primary':'Waterfall','name':'Waterfall','rank':1,'downloads':123,'members':['Waterfall','ModuleManager'],'checked':'2026-10-16','images':[{'url':url,'key':key,'source':'https://github.com/example/mod','credit':'Mod author','kind':'publisher-art','alt':'Publisher cover'}]}]}
        file=root/'manifest.json';file.write_text(json.dumps(data));return MediaLibrary(root, file),key
    def test_cached_artwork_is_available_offline_and_keeps_credit(self):
        with tempfile.TemporaryDirectory() as temp:
            library,key=self.fixture(Path(temp));(library.root/(key+'.img')).write_bytes(PNG)
            with patch('kerbal.media.public_url',side_effect=AssertionError('No network expected')):
                data,mime=library.fetch(key)
            self.assertEqual(data,PNG);self.assertEqual(mime,'image/png')
            self.assertEqual(library.summary('ModuleManager')['images'][0]['credit'],'Mod author')
    def test_main_project_image_is_cached_separately_from_publisher_gallery(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);library,gallery_key=self.fixture(root)
            data=json.loads(library.manifest.read_text())
            cover_url='https://media.forgecdn.net/avatars/example.png'
            cover_key=hashlib.sha256(cover_url.encode()).hexdigest()
            data['projects'][0]['mainImage']={'url':cover_url,'key':cover_key,'source':'https://www.curseforge.com/kerbal/ksp-mods/example','credit':'Publisher','kind':'project-logo','alt':'Project logo','contentSha256':hashlib.sha256(PNG).hexdigest()}
            library.manifest.write_text(json.dumps(data))
            library=MediaLibrary(root,library.manifest)
            (library.root/(cover_key+'.img')).write_bytes(PNG)
            self.assertEqual(library.fetch(cover_key),(PNG,'image/png'))
            summary=library.summary('Waterfall')
            self.assertEqual(summary['mainImage']['key'],cover_key)
            self.assertEqual(summary['images'][0]['key'],gallery_key)
    def test_unknown_keys_and_symlinks_do_not_read_or_fetch(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);library,key=self.fixture(root)
            for invalid in ['../state.sqlite3','0'*64,'http://127.0.0.1/']:
                with self.assertRaises(ManagerError):library.fetch(invalid)
            outside=root/'secret';outside.write_text('private')
            (library.root/(key+'.img')).symlink_to(outside)
            with self.assertRaises(ManagerError):library.fetch(key)
    def test_public_image_sources_reject_credentials_private_addresses_and_other_hosts(self):
        for url in ['http://i.imgur.com/test.png','https://user:password@i.imgur.com/test.png','https://127.0.0.1/test.png','https://example.com/test.png']:
            with self.assertRaises(ManagerError):public_url(url)
        with patch('kerbal.media.socket.getaddrinfo',return_value=[(socket.AF_INET,socket.SOCK_STREAM,6,'',('127.0.0.1',443))]):
            with self.assertRaises(ManagerError):public_url('https://i.imgur.com/test.png')
    def test_html_and_svg_are_never_served_as_artwork(self):
        for content in [b'<html>not an image</html>',b'<svg onload="alert(1)"></svg>']:
            with self.assertRaises(ManagerError):raster_type(content)
    def test_popular_collection_collapses_variants_but_full_search_keeps_packages(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);library,_=self.fixture(root);catalog=Catalog(metadata(root),media=library)
            result=catalog.search('1.12.5',collection='popular')
            self.assertEqual([m['id'] for m in result['items']],['Waterfall'])
            self.assertEqual(result['items'][0]['media']['rank'],1)
            self.assertEqual(catalog.search('1.12.5')['total'],2)
    def test_additional_reviewed_art_is_shared_without_changing_popular_selection(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);library,key=self.fixture(root)
            original=json.loads(library.manifest.read_text())
            original['projects'][0]['members']=['Waterfall']
            library.manifest.write_text(json.dumps(original))
            extra={'primary':'ModuleManager','name':'Module Manager','rank':None,'downloads':0,'members':['ModuleManager'],'checked':'2026-10-31','images':[], 'mainImage':original['projects'][0]['images'][0]}
            (root/'additional-projects.json').write_text(json.dumps({'projects':[extra]}))
            library=MediaLibrary(root,library.manifest);catalog=Catalog(metadata(root),media=library)
            self.assertEqual(library.summary('ModuleManager')['mainImage']['key'],key)
            self.assertEqual(len(library.projects),1)
            self.assertEqual([m['id'] for m in catalog.search('1.12.5',collection='popular')['items']],['Waterfall'])
            self.assertIsNotNone(catalog.detail('ModuleManager','1.12.5')['media']['mainImage'])
            (library.root/(key+'.img')).write_bytes(PNG)
            with patch('kerbal.media.public_url',side_effect=AssertionError('Already cached')):
                self.assertEqual(library.fetch(key),(PNG,'image/png'))

    def test_curated_manifest_has_100_distinct_projects_and_no_expiring_tokens(self):
        data=json.loads(MANIFEST.read_text());projects=data['projects']
        self.assertEqual(len(projects),100)
        self.assertEqual(len({p['primary'] for p in projects}),100)
        self.assertEqual(sorted(p['rank'] for p in projects),list(range(1,101)))
        members=[m for p in projects for m in p['members']]
        self.assertEqual(len(members),len(set(members)))
        for project in projects:
            self.assertIn(project['primary'],project['members'])
            self.assertLessEqual(len(project['images']),4)
            for asset in project['images']:
                self.assertTrue(asset['source'].startswith('https://'))
                self.assertTrue(asset['credit'])
                self.assertNotIn('jwt=',asset['url'])
                self.assertNotIn('X-Amz-',asset['url'])


if __name__=='__main__':unittest.main()
