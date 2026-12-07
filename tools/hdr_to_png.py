"""Pack a Radiance .hdr (RGBE) into a plain RGB PNG so Shopify accepts it as a theme asset (it refuses .hdr).
Lossless: the top half holds R,G,B mantissas, the bottom half holds the shared exponent E in the red channel.
nd-3d.js (studio()) unpacks it back into the same float lighting the 3D package ships.
Usage: python3 tools/hdr_to_png.py studio.hdr neuraldsp-jp-theme/assets/nd-studio-rgbe.png"""
import struct, sys, zlib


def read_hdr(path):
    b = open(path, 'rb').read()
    i = 0
    while True:  # header lines until a blank line
        j = b.index(b'\n', i); line = b[i:j]; i = j + 1
        if line == b'': break
    j = b.index(b'\n', i); res = b[i:j].split(); i = j + 1
    assert res[0] == b'-Y' and res[2] == b'+X', res
    h, w = int(res[1]), int(res[3])
    rows = []
    for _ in range(h):
        if w >= 8 and w < 32768 and b[i] == 2 and b[i + 1] == 2 and (b[i + 2] << 8 | b[i + 3]) == w:  # new RLE
            i += 4
            ch = [bytearray() for _ in range(4)]
            for c in range(4):
                while len(ch[c]) < w:
                    n = b[i]; i += 1
                    if n > 128: ch[c] += bytes([b[i]]) * (n - 128); i += 1
                    else: ch[c] += b[i:i + n]; i += n
            rows.append(ch)
        else:  # flat
            raw = b[i:i + 4 * w]; i += 4 * w
            rows.append([bytearray(raw[c::4]) for c in range(4)])
    return w, h, rows


def write_png(path, w, h, rgb_rows):
    raw = b''.join(b'\x00' + bytes(r) for r in rgb_rows)
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    open(path, 'wb').write(png)


w, h, rows = read_hdr(sys.argv[1])
out = []
for r, g, bl, e in rows:
    px = bytearray(3 * w); px[0::3] = r; px[1::3] = g; px[2::3] = bl; out.append(px)
for r, g, bl, e in rows:
    px = bytearray(3 * w); px[0::3] = e; out.append(px)
write_png(sys.argv[2], w, 2 * h, out)
print(f'{w}x{h} -> {sys.argv[2]} ({w}x{2 * h} png)')
