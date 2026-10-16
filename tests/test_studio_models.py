import base64
import struct
import unittest
from kerbal.files import ManagerError
from kerbal.studio.models import decode_mu


def s(value):
    data=value.encode();return bytes([len(data)])+data
def ints(*v):return struct.pack('<'+'i'*len(v),*v)
def floats(*v):return struct.pack('<'+'f'*len(v),*v)
def triangle(version):
    transform=s('root')+floats(1,2,3,0,0,0,1,1,1,1)+(floats(1) if version<3 else b'')
    mesh=ints(7,13,3,1,14)+floats(0,0,0,2,0,0,0,1,3)+ints(19,3,0,1,2,22)
    renderer=ints(8)+(b'\1\1' if version else b'')+ints(1,0)
    material=s('paint')+(s('KSP/Diffuse')+ints(0) if version>=4 else ints(1,0)+floats(1,1,0,0))
    return ints(76543,version)+s('asset')+transform+mesh+renderer+ints(10,1)+material+ints(12,1)+s('texture')+ints(0)


class ModelTests(unittest.TestCase):
    def test_all_six_versions_preserve_unity_geometry_and_materials(self):
        for version in range(6):
            scene=decode_mu(triangle(version));root=scene['root']
            self.assertEqual(root['position'],[1,2,3])
            self.assertEqual(scene['version'],version)
            self.assertEqual(root['materials'],[0])
            self.assertEqual(struct.unpack('<9f',base64.b64decode(root['mesh']['positions'])),(0,0,0,2,0,0,0,1,3))
            self.assertEqual(struct.unpack('<3I',base64.b64decode(root['mesh']['groups'][0])),(0,1,2))
            self.assertEqual(scene['materials'][0]['name'],'paint')

    def test_unknown_records_truncation_and_bad_counts_fail_safely(self):
        for data in (triangle(5)[:-1],ints(76543,99),triangle(5)+ints(999),ints(76543,5)+b'\xff'*8):
            with self.assertRaises(ManagerError):decode_mu(data)
        with self.assertRaises(ManagerError):decode_mu(triangle(5).replace(ints(13,3,1),ints(13,3000000,1)))


if __name__=='__main__':unittest.main()
