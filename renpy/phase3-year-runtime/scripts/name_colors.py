"""Nameplate colour tokens: choose and check (scene-fill, Founder 2026-11-26).

Every speaker gets a distinct colour: 16 heroines (member M01-M16) and the other voices
(나인기, player, narration, intruder). The nameplate is drawn in that colour with bold white
30px text on the white dialogue box, over light or dark scene backgrounds.
Checks (also run by tests/phase8/test_name_colors.py):
- white text on the colour: contrast >= 3.0 (WCAG large/bold text)
- colour vs the white box: >= 3.0 (non-text UI); colour vs a dark night background (#141a26): >= 1.8
- every pair of colours: CIE76 Lab distance >= 18
Usage: python3 scripts/name_colors.py --pick   (prints a proposal)
       python3 scripts/name_colors.py --check  (checks the seed values)
"""
import colorsys, json, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
WHITE, DARK = (255, 255, 255), (20, 26, 38)
MIN_TEXT, MIN_BOX, MIN_DARK, MIN_DE = 3.0, 3.0, 1.8, 18.0


def _lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(rgb):
    r, g, b = (_lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def lab(rgb):
    r, g, b = (_lin(c) for c in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def delta_e(a, b):
    return math.dist(lab(a), lab(b))


def rgb(hexstr):
    return tuple(int(hexstr[i:i + 2], 16) for i in (1, 3, 5))


def problems(colors):
    """colors: {owner: '#rrggbb'} -> list of problem strings."""
    out = []
    for owner, hx in sorted(colors.items()):
        c = rgb(hx)
        if contrast(c, WHITE) < MIN_TEXT:
            out.append(f'{owner} {hx}: white text contrast {contrast(c, WHITE):.2f} < {MIN_TEXT}')
        if contrast(c, DARK) < MIN_DARK:
            out.append(f'{owner} {hx}: vs dark background {contrast(c, DARK):.2f} < {MIN_DARK}')
    items = sorted(colors.items())
    for i, (a, ha) in enumerate(items):
        for b, hb in items[i + 1:]:
            d = delta_e(rgb(ha), rgb(hb))
            if d < MIN_DE:
                out.append(f'{a} {ha} vs {b} {hb}: Lab distance {d:.1f} < {MIN_DE}')
    return out


def pick(n=20, fixed=()):
    cands = []
    for h in range(0, 360, 4):
        for s in (0.45, 0.6, 0.75):
            for l in [x / 100 for x in range(18, 62, 3)]:
                c = tuple(round(v * 255) for v in colorsys.hls_to_rgb(h / 360, l, s))
                if MIN_TEXT + 0.3 <= contrast(c, WHITE) <= 7.5 and contrast(c, DARK) >= MIN_DARK + 0.2:
                    cands.append(c)
    chosen = [rgb(f) for f in fixed]
    if not chosen:
        chosen = [cands[0]]
    while len(chosen) < n:
        best = max(cands, key=lambda c: min(delta_e(c, x) for x in chosen))
        chosen.append(best)
    return ['#%02x%02x%02x' % c for c in chosen]


def seed_colors():
    seed = ROOT / 'db/seed'
    colors = {}
    for name, key in (('member', 'member_id'), ('speaker', 'speaker_id')):
        for line in (seed / (name + '.jsonl')).read_text().splitlines():
            row = json.loads(line)
            if row.get('name_color'):
                colors[name + ':' + row[key]] = row['name_color']
    # A speaker that names a cast inherits its member colour; it must not also carry its own.
    return colors


if __name__ == '__main__':
    if '--pick' in sys.argv:
        print(json.dumps(pick(), indent=1))
    else:
        bad = problems(seed_colors())
        print('\n'.join(bad) if bad else 'NAME COLORS OK: %d' % len(seed_colors()))
        sys.exit(1 if bad else 0)
