import json
from pathlib import Path
import tempfile
import unittest

from kerbal.catalog import Catalog
from kerbal.files import ManagerError


class CatalogFiltersTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.file = Path(self.temp.name) / 'catalog.json'
        releases = [
            {'identifier':'Engine', 'name':'Engine', 'version':'2', 'tags':['parts'], 'ksp_version':'1.12.5'},
            {'identifier':'Engine', 'name':'Engine', 'version':'1', 'tags':['parts'], 'ksp_version':'1.11.2'},
            {'identifier':'Radio', 'name':'Radio', 'version':'1', 'tags':['comms','science'], 'ksp_version_min':'1.10', 'ksp_version_max':'1.12'},
            {'identifier':'Other', 'name':'Other', 'version':'1', 'tags':['flags'], 'ksp_version':'1.12.5'},
        ]
        modules = {}
        for release in releases:
            modules.setdefault(release['identifier'], {'module_version':{}})['module_version'][release['version']] = release
        self.file.write_text(json.dumps({'available_modules': modules}))
        self.catalog = Catalog(self.file)

    def test_categories_are_multi_select_union(self):
        result = self.catalog.search('1.12.5', categories=['Parts Pack','Science'])
        self.assertEqual({m['id'] for m in result['items']}, {'Engine','Radio'})
        self.assertEqual([m['id'] for m in self.catalog.search('1.12.5', categories=['Miscellaneous'])['items']], ['Other'])

    def test_category_and_profile_compatibility_intersect(self):
        self.assertEqual(self.catalog.search('1.11.2', categories=['Parts Pack'])['items'][0]['version'], '1')
        self.assertEqual(self.catalog.search('1.10', categories=['Parts Pack'])['total'], 0)
        result = self.catalog.search('1.10', categories=['Parts Pack'], only_compatible=False)
        self.assertEqual(result['total'], 1)
        self.assertFalse(result['items'][0]['compatible'])

    def test_filter_options_and_validation(self):
        options = self.catalog.filter_options()
        self.assertIn('Twitch Integration', options['categories'])
        self.assertNotIn('versions', options)
        self.assertEqual(options['categorySource'], 'CKAN tags and descriptions')
        with self.assertRaises(ManagerError): self.catalog.search('1.12.5', categories=['made up'])
