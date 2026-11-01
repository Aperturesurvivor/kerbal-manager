"""Host-resolved chat references must identify real, unambiguous catalog mods."""
import json
from pathlib import Path
import tempfile
import unittest
from kerbal.catalog import Catalog
from test_manager import metadata


class ModReferenceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.file=metadata(self.root);self.catalog=Catalog(self.file)

    def add(self, identifier, name, **extra):
        data=json.loads(self.file.read_text());mod={'identifier':identifier,'name':name,'version':'1','ksp_version':'1.12.5',**extra}
        data['available_modules'][identifier]={'module_version':{'1':mod}};self.file.write_text(json.dumps(data))

    def test_only_mentioned_tool_results_become_cards_with_pinned_releases(self):
        candidates=self.catalog.search('1.12.5')['items']
        refs=self.catalog.references('Try Waterfall Core. Waterfall Core is a visual mod.',candidates)
        self.assertEqual(refs,[{'id':'Waterfall','version':'0.11.0'}])
        self.assertEqual(self.catalog.references('Waterfallish is unknown.',candidates),[])
        cards=self.catalog.reference_cards(refs,'1.12.5')
        self.assertEqual(cards[0]['name'],'Waterfall Core');self.assertTrue(cards[0]['compatible'])
        self.assertNotIn('resources',cards[0])

    def test_exact_bold_names_support_legacy_replies_without_fuzzy_guessing(self):
        self.add('MunksConfigs',"VAB Organizer - Munk's Configs")
        refs=self.catalog.references('Try **VAB Organizer – Munk’s Configs**, **Waterfall Core** and **Invented Mod**.')
        self.assertEqual([r['id'] for r in refs],['MunksConfigs','Waterfall'])
        self.assertEqual(self.catalog.references('**Waterfal** is misspelled.'),[])
        self.add('OtherWaterfall','Waterfall Core')
        self.assertEqual(self.catalog.references('**Waterfall Core** is ambiguous.'),[])
        self.assertEqual(self.catalog.references('Waterfall Core is ambiguous.',self.catalog.search('1.12.5')['items']),[])

    def test_longer_names_do_not_add_prefix_packages_and_references_are_bounded(self):
        self.add('Scale','Scale');self.add('ScaleRedist','Scale Redistributable')
        candidates=self.catalog.search('1.12.5')['items']
        self.assertEqual([r['id'] for r in self.catalog.references('Scale Redistributable',candidates)],['ScaleRedist'])
        for i in range(10):self.add('Mod'+str(i),'Named Mod '+str(i))
        self.assertEqual(len(self.catalog.references(' '.join('**Named Mod '+str(i)+'**' for i in range(10)))),6)

    def test_unknown_removed_dlc_and_model_media_are_not_rendered(self):
        self.add('Expansion','Expansion',kind='dlc')
        self.assertEqual(self.catalog.references('**Expansion**'),[])
        refs=[{'id':'Missing'},{'id':'Waterfall','version':'missing-release'},{'id':'Expansion'}]
        self.assertEqual(self.catalog.reference_cards(refs,'1.12.5'),[])
        cards=self.catalog.reference_cards([{'id':'Waterfall','media':{'path':'https://evil.invalid/image'}}],'1.12.5')
        self.assertIsNone(cards[0]['media'])
