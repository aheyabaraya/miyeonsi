"""Build game copies for the scene-fill step (deterministic, Pillow).

- backgrounds: originals outside git (docs/design/scene-fill/backgrounds.json storageRoot) -> images/backgrounds/<id>.jpg, 1600x900
- portraits: loom PR #29 finals (white background) -> images/portraits/<M>-portrait.png with the white background keyed out
  by edge flood fill (same method as the approved mock; a thin white rim remains, H8)
- ui frames: rounded box, nameplate and info badge matching docs/design/scene-fill/mock/m03-b5.jpg
Usage (repo root): python3 renpy/phase3-year-runtime/scripts/make_scene_assets.py
"""
import json, pathlib
from collections import deque
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parents[3]
GAME = ROOT / 'renpy/phase3-year-runtime/game'
PORTRAITS = pathlib.Path('/Users/yuminseog/loom_hq/storage/highlight/identity/final')
PORTRAIT_SIZE = (816, 1088)


def backgrounds():
    reg = json.loads((ROOT / 'docs/design/scene-fill/backgrounds.json').read_text())
    for b in reg['backgrounds']:
        src = pathlib.Path(reg['storageRoot']) / b['file']
        im = Image.open(src).convert('RGB').resize((1600, 900), Image.LANCZOS)
        im.save(GAME / 'images/backgrounds' / (b['backgroundID'] + '.jpg'), quality=90, optimize=True, progressive=False)


def key_white(im):
    w, h = im.size
    px = im.load()
    mask = Image.new('L', (w, h), 0)
    mk = mask.load()
    q = deque([(x, 0) for x in range(w)] + [(0, y) for y in range(h)] + [(w - 1, y) for y in range(h)])
    seen = set()
    while q:
        x, y = q.popleft()
        if (x, y) in seen or x < 0 or y < 0 or x >= w or y >= h:
            continue
        seen.add((x, y))
        r, g, b = px[x, y]
        if min(r, g, b) >= 236 and max(r, g, b) - min(r, g, b) <= 14:
            mk[x, y] = 255
            q.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    alpha = Image.eval(mask.filter(ImageFilter.GaussianBlur(1.2)), lambda v: 255 - v)
    out = im.copy()
    out.putalpha(alpha)
    return out


def portraits():
    for member in ('M01', 'M04', 'M08'):
        im = Image.open(PORTRAITS / member / (member + '-portrait.png')).convert('RGB')
        key_white(im).resize(PORTRAIT_SIZE, Image.LANCZOS).save(GAME / 'images/portraits' / (member + '-portrait.png'), optimize=True)


def rounded(size, radius, fill, outline=None, width=0, scale=4):
    big = Image.new('RGBA', (size[0] * scale, size[1] * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle((0, 0, big.width - 1, big.height - 1), radius=radius * scale, fill=fill,
                        outline=outline, width=width * scale)
    return big.resize(size, Image.LANCZOS)


def ui():
    # Mock: box (60,690)-(1540,870) r22 white a225, border (150,170,210) 3px; nameplate (90,650)-(330,705) r16 (120,150,215,240);
    # badge (1040,24)-(1576,70) r12 solid black.
    rounded((120, 120), 22, (255, 255, 255, 225), (150, 170, 210, 255), 3).save(GAME / 'images/ui/scene-dialogue-box.png')
    # White plate tinted at runtime with the speaker's nameColor token (speakers.*.nameColor).
    rounded((80, 80), 16, (255, 255, 255, 240)).save(GAME / 'images/ui/scene-nameplate.png')
    rounded((60, 60), 12, (0, 0, 0, 255)).save(GAME / 'images/ui/scene-badge.png')
    # Choice rows inside the grown dialogue box (idle / hover-focus-selected / unavailable).
    rounded((60, 60), 12, (242, 245, 252, 235), (201, 212, 238, 255), 2).save(GAME / 'images/ui/scene-choice-row.png')
    rounded((60, 60), 12, (222, 232, 253, 250), (120, 150, 215, 255), 3).save(GAME / 'images/ui/scene-choice-row-focus.png')
    rounded((60, 60), 12, (236, 238, 242, 220), (214, 218, 226, 255), 2).save(GAME / 'images/ui/scene-choice-row-off.png')


if __name__ == '__main__':
    import sys
    if '--ui' not in sys.argv:
        backgrounds()
        portraits()
    ui()
