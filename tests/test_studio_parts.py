from pathlib import Path
import tempfile
import unittest
from kerbal.files import ManagerError
from kerbal.studio.parts import PartIndex

PART='''PART
{
 name = pod
 title = #pod
 category = Pods
 mesh = model.mu
 rescaleFactor = 2
 node_stack_top = 0,1,0,0,1,0,1
 mass = 1
 cost = 42
 MODULE
 {
  name = ModuleCommand
 }
}
'''


class PartsTests(unittest.TestCase):
    def fixture(self,root):
        folder=root/'GameData/Example/Parts';folder.mkdir(parents=True)
        (folder/'part.cfg').write_text(PART);(folder/'model.mu').write_bytes(b'model')
        (root/'GameData/localization.cfg').write_text('Localization\n{\nen-us\n{\n#pod = Localized pod\n}\n}\n')
        return folder

    def test_real_index_localizes_scales_nodes_and_resolves_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);folder=self.fixture(root);index=PartIndex(root,{})
            index.scan();pod=index.parts['pod']
            self.assertEqual(pod['title'],'Localized pod')
            self.assertEqual(pod['nodes'][0]['position'],[0,2,0])
            self.assertEqual(index.asset(pod['models'][0]['asset']),(folder/'model.mu').resolve())
            self.assertTrue(pod['placementAllowed']);self.assertEqual(pod['fidelity'],'raw')
            before=index.signature;(folder/'part.cfg').write_text(PART+'// changed\n');index.scan()
            self.assertNotEqual(index.signature,before)

    def test_duplicate_and_dynamic_definitions_are_not_placeable(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);folder=self.fixture(root)
            (folder/'duplicate.cfg').write_text(PART)
            index=PartIndex(root,{});index.scan();self.assertFalse(index.parts['pod']['placementAllowed'])
            (folder/'duplicate.cfg').unlink();(folder/'part.cfg').write_text(PART.replace('ModuleCommand','UnknownProceduralPlugin'))
            index.scan();self.assertFalse(index.parts['pod']['placementAllowed'])

    def test_model_transforms_and_missing_mesh_are_explicit(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);folder=self.fixture(root)
            (folder/'part.cfg').write_text(PART.replace('mesh = model.mu','MODEL\n {\n model = Example/Parts/model\n position = 1,0,0\n scale = 2,3,4\n }'))
            index=PartIndex(root,{});index.scan();self.assertEqual(index.parts['pod']['models'][0]['position'],[2,0,0])
            (folder/'model.mu').unlink();index.scan();self.assertFalse(index.parts['pod']['placementAllowed'])

    def test_symlink_and_unknown_asset_never_escape_profile(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);folder=self.fixture(root);outside=root/'private';outside.write_bytes(b'secret')
            (folder/'model.mu').unlink();(folder/'model.mu').symlink_to(outside)
            index=PartIndex(root,{});index.scan();self.assertFalse(index.parts['pod']['placementAllowed'])
            with self.assertRaises(ManagerError):index.asset('../private')


if __name__=='__main__':unittest.main()
