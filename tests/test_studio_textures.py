import struct
import unittest
import zlib
from kerbal.files import ManagerError
from kerbal.studio.textures import texture_image


def dds(fourcc,payload,width=4,height=4):
    header=bytearray(128);header[:4]=b'DDS ';struct.pack_into('<I',header,4,124)
    struct.pack_into('<II',header,12,height,width);struct.pack_into('<I',header,76,32);header[84:88]=fourcc
    return bytes(header)+payload

def pixels(png):
    pos=8;data=b''
    while pos<len(png):
        size=struct.unpack_from('>I',png,pos)[0];kind=png[pos+4:pos+8]
        if kind==b'IDAT':data+=png[pos+8:pos+8+size]
        pos+=12+size
    return zlib.decompress(data)


class TextureTests(unittest.TestCase):
    def test_dxt1_red_block_and_transparent_selector(self):
        data,mime=texture_image(dds(b'DXT1',struct.pack('<HHI',0xf800,0x07e0,0)))
        self.assertEqual(mime,'image/png');self.assertEqual(pixels(data)[:9],b'\0\xff\0\0\xff\xff\0\0\xff')
        data,_=texture_image(dds(b'DXT1',struct.pack('<HHI',0,0xffff,0xffffffff),1,1))
        self.assertEqual(pixels(data),b'\0\0\0\0\0')

    def test_dxt5_alpha_and_bounds(self):
        data,_=texture_image(dds(b'DXT5',bytes([128,0])+b'\0'*6+struct.pack('<HHI',0xffff,0,0),1,1))
        self.assertEqual(pixels(data),b'\0\xff\xff\xff\x80')
        for raw in (b'<svg/>',dds(b'DXT5',b'\0'),dds(b'DXT1',b'\0'*8,9000,9000)):
            with self.assertRaises(ManagerError):texture_image(raw)


if __name__=='__main__':unittest.main()
