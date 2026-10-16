import unittest
from kerbal.files import ManagerError
from kerbal.studio.config import ConfigDocument
from kerbal.studio.craft import CraftDocument

SOURCE = b'\xef\xbb\xbfship = Original // keep\r\ntype = VAB\r\nPART\r\n{\r\n\tpart = pod_1\r\n\tpos = 0,0,0\r\n\trot = 0,0,0,1\r\n\tlink = tank_2\r\n\tMODULE\r\n\t{\r\n\t\tname = MysteryPlugin\r\n\t\tunknown = a=b // mod data\r\n\t}\r\n}\r\nPART\r\n{\r\n\tpart = tank_2\r\n\tpos = 0,-1,0\r\n\trot = 0,0,0,1\r\n\tRESOURCE\r\n\t{\r\n\t\tname = Fuel\r\n\t\tamount = 2\r\n\t\tmaxAmount = 10\r\n\t}\r\n}\r\n'


class CraftTests(unittest.TestCase):
    def test_noop_retains_every_byte_and_repeated_values(self):
        doc=ConfigDocument.parse(SOURCE)
        self.assertEqual(doc.to_bytes(),SOURCE)
        self.assertEqual(doc.root.children('PART')[0].get('link'),'tank_2')
        self.assertEqual(CraftDocument(SOURCE).summary()['instances'][1]['parent'],'pod_1')

    def test_rename_only_replaces_the_value(self):
        result=CraftDocument(SOURCE).apply({'type':'rename','name':'New ship'}, {})
        self.assertEqual(result,SOURCE.replace(b'Original',b'New ship'))

    def test_transform_resource_and_stage_preserve_unknown_module(self):
        doc=CraftDocument(SOURCE)
        result=doc.apply({'type':'transform','id':'tank_2','position':[2,-1,3],'rotation':[0,0,0,1]}, {})
        self.assertIn(b'unknown = a=b // mod data\r\n',result)
        self.assertEqual(CraftDocument(result).summary()['instances'][1]['position'],[2,-1,3])
        result=CraftDocument(result).apply({'type':'resource','id':'tank_2','name':'Fuel','amount':7}, {})
        self.assertIn(b'amount = 7\r\n',result)
        result=CraftDocument(result).apply({'type':'stage','id':'tank_2','stage':3}, {})
        self.assertEqual(CraftDocument(result).summary()['instances'][1]['stage'],3)
        with self.assertRaises(ManagerError):CraftDocument(result).apply({'type':'resource','id':'tank_2','name':'Fuel','amount':11},{})

    def test_bad_graph_is_preserved_but_not_editable(self):
        for data in [SOURCE.replace(b'tank_2',b'pod_1'),SOURCE.replace(b'link = tank_2',b'link = missing_3'),SOURCE.replace(b'\tpart = tank_2',b'\tlink = pod_1\r\n\tpart = tank_2')]:
            craft=CraftDocument(data)
            self.assertTrue(craft.summary()['preservationOnly'])
            self.assertEqual(craft.to_bytes(),data)
            with self.assertRaises(ManagerError):craft.apply({'type':'stage','id':'pod_1','stage':1},{})

    def test_invalid_numbers_and_parser_bounds(self):
        for data in [b'PART\n{',b'}',b'A\n{\n'*130+b'}\n'*130,b'ship = '+b'a'*(16*1024**2)]:
            with self.assertRaises(ManagerError):ConfigDocument.parse(data)
        with self.assertRaises(ManagerError):CraftDocument(SOURCE).apply({'type':'transform','id':'pod_1','position':[float('nan'),0,0]}, {})

    def test_unknown_setting_is_not_editable(self):
        with self.assertRaises(ManagerError):CraftDocument(SOURCE).apply({'type':'setting','id':'pod_1','module':'MysteryPlugin','field':'unknown','value':'changed'}, {})

    def test_legacy_encoding_and_extended_attachment_references_survive(self):
        data=SOURCE[3:].replace(b'Original',b'Old\xa8ship').replace(b'\tlink = tank_2',b'\tlink = tank_2\r\n\tattN = bottom,tank_2_0|-1|0_0|1|0\r\n\tattN = top,Null_0_0|1|0_0|-1|0')
        doc=CraftDocument(data)
        self.assertEqual(doc.validate(),[])
        self.assertEqual(doc.to_bytes(),data)
        self.assertEqual(doc.apply({'type':'stage','id':'pod_1','stage':2},{}).count(b'Old\xa8ship'),1)


if __name__=='__main__':unittest.main()
