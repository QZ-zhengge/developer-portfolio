"""Generate map marker icons for WeChat mini program."""
import struct, zlib, os

def create_png(width, height, pixels):
    def chunk(chunk_type, data):
        c = chunk_type + data
        crc = struct.pack('>I', zlib.crc32(c) & 0xffffffff)
        return struct.pack('>I', len(data)) + c + crc
    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0))
    raw = b''
    for row in pixels:
        raw += b'\x00'
        for r, g, b, a in row:
            raw += struct.pack('BBBB', r, g, b, a)
    idat = chunk(b'IDAT', zlib.compress(raw))
    iend = chunk(b'IEND', b'')
    return sig + ihdr + idat + iend

def make_marker(color, size=50):
    pixels = [[(0,0,0,0)]*size for _ in range(size)]
    cx = size // 2
    # Draw circle marker
    r = size // 2 - 4
    for y in range(size):
        for x in range(size):
            dist = ((x-cx)**2 + (y-cx)**2) ** 0.5
            if dist <= r:
                pixels[y][x] = (*color, 255)
            elif dist <= r + 2:
                pixels[y][x] = (*[max(0, c-30) for c in color], 200)
    return create_png(size, size, pixels)

def main():
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'images')
    os.makedirs(out_dir, exist_ok=True)
    
    # Active (completed checkpoint)
    png = make_marker((76, 175, 80))  # green
    with open(os.path.join(out_dir, 'marker-active.png'), 'wb') as f:
        f.write(png)
    
    # Inactive
    png = make_marker((153, 153, 153))  # gray
    with open(os.path.join(out_dir, 'marker.png'), 'wb') as f:
        f.write(png)
    
    print('Map markers created!')

if __name__ == '__main__':
    main()
