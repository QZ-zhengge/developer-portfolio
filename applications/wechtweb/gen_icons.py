"""Generate simple PNG tab bar icons for WeChat mini program."""
import struct
import zlib
import os

def create_png(width, height, pixels):
    """Create a PNG file from pixel data. pixels is list of rows, each row is list of (r,g,b,a) tuples."""
    def chunk(chunk_type, data):
        c = chunk_type + data
        crc = struct.pack('>I', zlib.crc32(c) & 0xffffffff)
        return struct.pack('>I', len(data)) + c + crc

    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0))  # 8-bit RGBA

    raw = b''
    for row in pixels:
        raw += b'\x00'  # filter none
        for r, g, b, a in row:
            raw += struct.pack('BBBB', r, g, b, a)

    idat = chunk(b'IDAT', zlib.compress(raw))
    iend = chunk(b'IEND', b'')
    return sig + ihdr + idat + iend


def make_home_icon(size=81, color=(153,153,153)):
    """Home icon - simple house shape."""
    pixels = [[(0,0,0,0)]*size for _ in range(size)]
    cx, cy = size//2, size//2

    # Roof triangle
    roof_top = 8
    roof_bottom = 38
    for y in range(roof_top, roof_bottom):
        progress = (y - roof_top) / (roof_bottom - roof_top)
        half_w = int(progress * 32)
        for x in range(cx - half_w, cx + half_w + 1):
            if 0 <= x < size and 0 <= y < size:
                pixels[y][x] = (*color, 255)

    # Body rectangle
    body_top = 38
    body_bottom = 68
    for y in range(body_top, body_bottom):
        for x in range(cx - 22, cx + 23):
            if 0 <= x < size and 0 <= y < size:
                pixels[y][x] = (*color, 255)

    # Door
    door_top = 48
    door_bottom = 68
    for y in range(door_top, door_bottom):
        for x in range(cx - 7, cx + 8):
            if 0 <= x < size and 0 <= y < size:
                pixels[y][x] = (0,0,0,0)

    return create_png(size, size, pixels)


def make_rank_icon(size=81, color=(153,153,153)):
    """Rank/Trophy icon - podium style."""
    pixels = [[(0,0,0,0)]*size for _ in range(size)]

    # Three bars (podium)
    bars = [
        (20, 55, 38, 70, 8),   # left bar
        (36, 40, 54, 70, 8),   # center bar (tallest)
        (52, 50, 70, 70, 8),   # right bar
    ]
    for x1, y1, x2, y2, _ in bars:
        for y in range(y1, y2):
            for x in range(x1, x2):
                if 0 <= x < size and 0 <= y < size:
                    pixels[y][x] = (*color, 255)

    # Star on top of center bar
    star_cx, star_cy = 45, 30
    for dy in range(-8, 9):
        for dx in range(-8, 9):
            if abs(dx) + abs(dy) <= 10:
                x, y = star_cx + dx, star_cy + dy
                if 0 <= x < size and 0 <= y < size:
                    pixels[y][x] = (*color, 255)

    return create_png(size, size, pixels)


def make_my_icon(size=81, color=(153,153,153)):
    """My/Profile icon - person silhouette."""
    pixels = [[(0,0,0,0)]*size for _ in range(size)]
    cx = size // 2

    # Head circle
    head_cx, head_cy, head_r = cx, 22, 12
    for y in range(head_cy - head_r - 2, head_cy + head_r + 2):
        for x in range(head_cx - head_r - 2, head_cx + head_r + 2):
            if (x - head_cx)**2 + (y - head_cy)**2 <= head_r**2:
                if 0 <= x < size and 0 <= y < size:
                    pixels[y][x] = (*color, 255)

    # Body arc
    body_top = 40
    body_bottom = 68
    for y in range(body_top, body_bottom):
        progress = (y - body_top) / (body_bottom - body_top)
        half_w = int(10 + progress * 18)
        for x in range(cx - half_w, cx + half_w + 1):
            if 0 <= x < size and 0 <= y < size:
                pixels[y][x] = (*color, 255)

    return create_png(size, size, pixels)


def main():
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'images')
    os.makedirs(out_dir, exist_ok=True)

    inactive_color = (153, 153, 153)  # #999999
    active_color = (76, 175, 80)      # #4CAF50

    icons = {
        'home': make_home_icon,
        'rank': make_rank_icon,
        'my': make_my_icon,
    }

    for name, gen_func in icons.items():
        # Inactive
        png_data = gen_func(color=inactive_color)
        path = os.path.join(out_dir, f'{name}.png')
        with open(path, 'wb') as f:
            f.write(png_data)
        print(f'Created: {path} ({len(png_data)} bytes)')

        # Active
        png_data = gen_func(color=active_color)
        path = os.path.join(out_dir, f'{name}-active.png')
        with open(path, 'wb') as f:
            f.write(png_data)
        print(f'Created: {path} ({len(png_data)} bytes)')

    print('All icons generated!')


if __name__ == '__main__':
    main()
