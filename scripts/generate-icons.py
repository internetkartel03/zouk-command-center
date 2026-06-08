#!/usr/bin/env python3
"""Generate Zouk Command Center PWA icons — pure stdlib + numpy"""
import struct, zlib, os, math, sys

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False
    print("numpy not found — using pure Python (slower)")

OUT = os.path.join(os.path.dirname(__file__), '..', 'icons')
os.makedirs(OUT, exist_ok=True)

# ── PNG encoder ──────────────────────────────────────────────────────────────
def encode_png(rgba):
    """rgba: H×W×4 uint8 array (or list of rows)"""
    h, w = len(rgba), len(rgba[0]) if not HAS_NUMPY else rgba.shape[:2]

    def chunk(tag, data):
        c = tag + data
        return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xFFFFFFFF)

    ihdr = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)
    raw = bytearray()
    for row in (rgba if not HAS_NUMPY else rgba):
        raw.append(0)
        if HAS_NUMPY:
            raw.extend(row.flatten().tolist())
        else:
            for px in row:
                raw.extend(px)

    return (b'\x89PNG\r\n\x1a\n' +
            chunk(b'IHDR', ihdr) +
            chunk(b'IDAT', zlib.compress(bytes(raw), 9)) +
            chunk(b'IEND', b''))

# ── ICO encoder ───────────────────────────────────────────────────────────────
def encode_ico(size_pngs):
    n = len(size_pngs)
    header = struct.pack('<HHH', 0, 1, n)
    offset = 6 + n * 16
    dirs, data = b'', b''
    for size, png in size_pngs:
        s = size if size < 256 else 0
        dirs += struct.pack('<BBBBHHII', s, s, 0, 0, 1, 32, len(png), offset)
        offset += len(png)
        data += png
    return header + dirs + data

# ── Icon pixel renderer ───────────────────────────────────────────────────────
def render_zouk(size, maskable=False):
    if HAS_NUMPY:
        return _render_np(size, maskable)
    else:
        return _render_py(size, maskable)

def _render_np(size, maskable):
    import numpy as np
    yi, xi = np.mgrid[0:size, 0:size]
    nx = xi.astype(float) / size
    ny = yi.astype(float) / size
    cx = nx - 0.5
    cy = ny - 0.5

    R = np.full((size, size), 9,  dtype=np.float32)
    G = np.full((size, size), 9,  dtype=np.float32)
    B = np.full((size, size), 13, dtype=np.float32)
    A = np.ones ((size, size),    dtype=np.float32) * 255

    # Rounded-rect clip for non-maskable
    if not maskable:
        cr = 0.18
        ax, ay = np.abs(cx), np.abs(cy)
        corner_dist = np.sqrt(np.maximum(ax - (0.5 - cr), 0)**2 +
                              np.maximum(ay - (0.5 - cr), 0)**2)
        outside = corner_dist > cr
        A[outside] = 0

    # Red radial glow
    d = np.sqrt(cx**2 + cy**2)
    glow = np.clip(1.0 - d / 0.50, 0, 1) ** 1.4
    R += glow * 90
    B += glow * 5

    # Subtle red ring
    ring = np.abs(d - 0.40) < 0.025
    R[ring] = 196; G[ring] = 18; B[ring] = 48

    # Z shape
    pad   = 0.10 if maskable else 0.0
    mg    = 0.16 + pad
    bh    = 0.10
    thick = 0.115

    top = (nx >= mg) & (nx <= 1-mg) & (ny >= mg)      & (ny <= mg+bh)
    bot = (nx >= mg) & (nx <= 1-mg) & (ny >= 1-mg-bh) & (ny <= 1-mg)

    x0, y0 = 1-mg, mg+bh*0.5
    x1, y1 = mg,   1-mg-bh*0.5
    ddx, ddy = x1-x0, y1-y0
    lsq = ddx*ddx + ddy*ddy
    t = np.clip(((nx-x0)*ddx + (ny-y0)*ddy) / lsq, 0, 1)
    dist_line = np.sqrt((nx - (x0+t*ddx))**2 + (ny - (y0+t*ddy))**2)
    diag = dist_line <= thick*0.5

    on_z = top | bot | diag
    # Chrome gradient on Z
    chrome = 180 + (nx * 40 + (1-ny) * 30).astype(np.float32)
    chrome = np.clip(chrome, 160, 240)
    R[on_z] = chrome[on_z]
    G[on_z] = chrome[on_z] * 0.93
    B[on_z] = chrome[on_z] * 0.88

    A[A < 255] = 0  # crisp edges
    return np.stack([np.clip(R,0,255).astype(np.uint8),
                     np.clip(G,0,255).astype(np.uint8),
                     np.clip(B,0,255).astype(np.uint8),
                     A.astype(np.uint8)], axis=2)

def _render_py(size, maskable):
    """Pure Python fallback (slow but correct)"""
    rows = []
    cr = 0.18
    mg = 0.16 + (0.10 if maskable else 0)
    bh = 0.10
    thick = 0.115
    x0, y0 = 1-mg, mg+bh*0.5
    x1, y1 = mg,   1-mg-bh*0.5
    ddx, ddy = x1-x0, y1-y0
    lsq = ddx*ddx + ddy*ddy

    for yi in range(size):
        row = []
        ny = yi / size
        cy = ny - 0.5
        for xi in range(size):
            nx = xi / size
            cx = nx - 0.5
            ax, ay = abs(cx), abs(cy)

            # Transparency
            a = 255
            if not maskable:
                cd = math.sqrt(max(ax-(0.5-cr),0)**2 + max(ay-(0.5-cr),0)**2)
                if cd > cr: a = 0

            d = math.sqrt(cx*cx + cy*cy)
            glow = max(0, 1 - d/0.50)**1.4

            r = min(255, 9 + glow*90)
            g = 9.0
            b = min(255, 13 + glow*5)

            # Ring
            if abs(d - 0.40) < 0.025:
                r, g, b = 196, 18, 48

            # Z
            top = mg <= nx <= 1-mg and mg <= ny <= mg+bh
            bot = mg <= nx <= 1-mg and 1-mg-bh <= ny <= 1-mg
            t = max(0, min(1, ((nx-x0)*ddx + (ny-y0)*ddy) / lsq))
            dl = math.sqrt((nx-(x0+t*ddx))**2 + (ny-(y0+t*ddy))**2)
            diag = dl <= thick*0.5

            if top or bot or diag:
                chrome = min(240, 180 + nx*40 + (1-ny)*30)
                r, g, b = chrome, chrome*0.93, chrome*0.88

            row.append((int(r), int(g), int(b), a))
        rows.append(row)
    return rows

# ── Generate all icons ────────────────────────────────────────────────────────
print("Generating Zouk icons...")

for name, size, maskable in [
    ("icon-192.png",         192, False),
    ("icon-512.png",         512, False),
    ("maskable-icon-512.png",512, True ),
    ("apple-touch-icon.png", 180, True ),
]:
    px = render_zouk(size, maskable)
    with open(os.path.join(OUT, name), 'wb') as f:
        f.write(encode_png(px))
    print(f"  OK {name}")

# favicon.ico (16 + 32)
pngs_ico = [(s, encode_png(render_zouk(s, False))) for s in [16, 32]]
with open(os.path.join(OUT, 'favicon.ico'), 'wb') as f:
    f.write(encode_ico(pngs_ico))
print("  OK favicon.ico")

print("Done -- all icons generated in icons/")
