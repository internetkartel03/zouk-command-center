#!/usr/bin/env python3
"""Resize zouk-logo-source.png into all PWA icon sizes using stdlib only."""
import struct, zlib, os, sys

SRC = os.path.join(os.path.dirname(__file__), '..', 'zouk-logo-source.png')
OUT = os.path.join(os.path.dirname(__file__), '..', 'icons')
os.makedirs(OUT, exist_ok=True)

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

if not HAS_PIL:
    # Try to install Pillow
    import subprocess
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'Pillow', '-q'])
    from PIL import Image
    HAS_PIL = True

src = Image.open(SRC).convert('RGBA')
print(f"Source: {src.size[0]}x{src.size[1]}")

ICONS = [
    ('icon-192.png',          192, False),
    ('icon-512.png',          512, False),
    ('maskable-icon-512.png', 512, True ),
    ('apple-touch-icon.png',  180, True ),
]

def make_icon(img, size, maskable):
    # Make square with black background
    canvas = Image.new('RGBA', (size, size), (0, 0, 0, 255))
    if maskable:
        # Full bleed (safe zone = 80%)
        inner = int(size * 1.0)
        resized = img.resize((inner, inner), Image.LANCZOS)
        canvas.paste(resized, (0, 0), resized)
    else:
        # Slightly padded (10% each side)
        pad = int(size * 0.06)
        inner = size - pad * 2
        resized = img.resize((inner, inner), Image.LANCZOS)
        canvas.paste(resized, (pad, pad), resized)
    # Convert to RGB (black bg)
    final = Image.new('RGB', (size, size), (0, 0, 0))
    final.paste(canvas, mask=canvas.split()[3])
    return final

for name, size, maskable in ICONS:
    icon = make_icon(src, size, maskable)
    icon.save(os.path.join(OUT, name), 'PNG', optimize=True)
    print(f"  OK {name} ({size}x{size})")

# favicon.ico with 16 and 32
ico_sizes = []
for s in [16, 32, 48]:
    icon = make_icon(src, s, False)
    ico_sizes.append(icon)
ico_sizes[0].save(os.path.join(OUT, 'favicon.ico'), format='ICO',
                  sizes=[(16,16),(32,32),(48,48)])
print("  OK favicon.ico (16/32/48)")
print("Done -- all icons written to icons/")
