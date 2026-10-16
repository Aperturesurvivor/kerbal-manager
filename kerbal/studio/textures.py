"""Small DDS DXT1/DXT5 decoder with a portable PNG fallback; no packages."""
import struct
import zlib
from ..files import ManagerError


def png_rgba(width,height,pixels):
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    scan=b''.join(b'\0'+pixels[y*width*4:(y+1)*width*4] for y in range(height))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(scan,3))+chunk(b'IEND',b'')


def color565(value):return ((value>>11)*255//31,((value>>5)&63)*255//63,(value&31)*255//31,255)


def texture_image(data):
    if len(data)>64*1024**2:raise ManagerError('Texture exceeds the input limit.')
    if data.startswith(b'\x89PNG\r\n\x1a\n') and len(data)>=24:
        width,height=struct.unpack_from('>II',data,16);mime='image/png'
        if not 0<width<=8192 or not 0<height<=8192 or width*height>16000000:raise ManagerError('Texture dimensions exceed their limit.')
        return data,mime
    if data.startswith(b'\xff\xd8\xff'):return data,'image/jpeg'
    if len(data)<128 or data[:4]!=b'DDS ' or struct.unpack_from('<I',data,4)[0]!=124:raise ManagerError('Unsupported texture format.')
    height,width=struct.unpack_from('<II',data,12)
    if not 0<width<=8192 or not 0<height<=8192 or width*height>16000000:raise ManagerError('Texture dimensions exceed their limit.')
    fourcc=data[84:88];output=bytearray(width*height*4);offset=128
    if fourcc not in (b'DXT1',b'DXT5'):
        bits=struct.unpack_from('<I',data,88)[0]
        if fourcc!=b'\0'*4 or bits!=32 or len(data)<128+width*height*4:raise ManagerError('Unsupported DDS compression.')
        masks=struct.unpack_from('<4I',data,92)
        for n in range(width*height):
            value=struct.unpack_from('<I',data,128+n*4)[0]
            for c,mask in enumerate(masks):
                if not mask:output[n*4+c]=255 if c==3 else 0;continue
                shift=(mask&-mask).bit_length()-1;output[n*4+c]=((value&mask)>>shift)*255//(mask>>shift)
        return png_rgba(width,height,output),'image/png'
    block_size=8 if fourcc==b'DXT1' else 16
    needed=((width+3)//4)*((height+3)//4)*block_size
    if len(data)<128+needed:raise ManagerError('DDS texture data is truncated.')
    for by in range(0,height,4):
        for bx in range(0,width,4):
            alpha=[255]*16
            if fourcc==b'DXT5':
                a,b=data[offset:offset+2];selectors=int.from_bytes(data[offset+2:offset+8],'little');offset+=8
                palette=[a,b]+([((7-i)*a+i*b)//7 for i in range(1,7)] if a>b else [((5-i)*a+i*b)//5 for i in range(1,5)]+[0,255])
                alpha=[palette[(selectors>>(3*i))&7] for i in range(16)]
            c0,c1,selectors=struct.unpack_from('<HHI',data,offset);offset+=8
            a=color565(c0);b=color565(c1)
            if c0>c1 or fourcc==b'DXT5':palette=[a,b,tuple((2*a[i]+b[i])//3 for i in range(4)),tuple((a[i]+2*b[i])//3 for i in range(4))]
            else:palette=[a,b,tuple((a[i]+b[i])//2 for i in range(4)),(0,0,0,0)]
            for pixel in range(16):
                x=bx+pixel%4;y=by+pixel//4
                if x>=width or y>=height:continue
                color=palette[(selectors>>(pixel*2))&3];start=(y*width+x)*4
                output[start:start+4]=bytes((*color[:3],alpha[pixel] if fourcc==b'DXT5' else color[3]))
    return png_rgba(width,height,output),'image/png'
