import unittest
from kerbal.files import ManagerError
from kerbal.studio.craft import CraftDocument
from test_studio_craft import SOURCE

PARTS={name:{'id':name,'placementAllowed':True,'nodes':[{'name':'top','position':[0,1,0],'direction':[0,1,0],'type':'stack'},{'name':'bottom','position':[0,-1,0],'direction':[0,-1,0],'type':'stack'},{'name':'srfAttach','position':[0,0,0],'direction':[1,0,0],'type':'surface'}],'resources':[],'template':''} for name in ('pod','tank')}
EMPTY=b'ship = Test\ntype = VAB\n'


class AssemblyTests(unittest.TestCase):
    def test_new_root_and_stack_placement_make_a_connected_graph(self):
        result=CraftDocument(EMPTY).apply({'type':'add','part':'pod'},PARTS)
        root=CraftDocument(result).summary()['instances'][0]
        result=CraftDocument(result).apply({'type':'add','part':'tank','parent':root['id'],'parentNode':'top','childNode':'bottom'},PARTS)
        ship=CraftDocument(result).summary();self.assertEqual(ship['issues'],[])
        self.assertEqual(ship['instances'][1]['position'],[0,2,0]);self.assertEqual(ship['instances'][1]['parent'],root['id'])
        with self.assertRaises(ManagerError):CraftDocument(result).apply({'type':'add','part':'tank','parent':root['id'],'parentNode':'top','childNode':'bottom'},PARTS)

    def test_subtree_transform_moves_children_and_keeps_mod_data(self):
        result=CraftDocument(SOURCE).apply({'type':'transform','id':'pod_1','position':[2,0,0],'rotation':[0,0,1,0]},PARTS)
        ship=CraftDocument(result).summary()
        self.assertEqual(ship['instances'][1]['position'],[2,1,0]);self.assertIn(b'unknown = a=b // mod data',result)

    def test_duplicate_references_and_remove_are_consistent(self):
        result=CraftDocument(SOURCE).apply({'type':'duplicate','id':'tank_2','offset':[2,0,0]},PARTS)
        ship=CraftDocument(result).summary();self.assertEqual(len(ship['instances']),3);self.assertFalse(ship['preservationOnly'])
        clone=ship['instances'][-1];self.assertEqual(clone['position'],[2,-1,0]);self.assertEqual(clone['parent'],'pod_1')
        result=CraftDocument(result).apply({'type':'remove','id':'tank_2'},PARTS)
        self.assertFalse(CraftDocument(result).validate());self.assertNotIn('tank_2',[p['id'] for p in CraftDocument(result).summary()['instances']])
        self.assertNotIn(b'\r\r\n',result)

    def test_radial_and_mirror_groups_have_real_instances(self):
        for mode,count in [('radial',4),('mirror',2)]:
            result=CraftDocument(SOURCE).apply({'type':'symmetry','id':'tank_2','mode':mode,'count':count},PARTS)
            ship=CraftDocument(result).summary();self.assertEqual(len(ship['instances']),count+1);self.assertFalse(ship['preservationOnly'])
            self.assertEqual(len({p['id'] for p in ship['instances']}),count+1)
            self.assertIn(b'sym = ',result)

    def test_reparent_cycle_and_missing_part_are_rejected(self):
        with self.assertRaises(ManagerError):CraftDocument(SOURCE).apply({'type':'attach','id':'pod_1','parent':'tank_2','mode':'surface'},PARTS)
        with self.assertRaises(ManagerError):CraftDocument(EMPTY).apply({'type':'add','part':'missing'},PARTS)


if __name__=='__main__':unittest.main()
