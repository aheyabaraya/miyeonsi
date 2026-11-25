#!/usr/bin/env python3
"""Assemble the design book into a folder that can be published as one private page.

The repository copy (docs/design-book/index.html) loads parts and documents by
relative path from the repo root. The published copy keeps the same page but
reads documents from a `repo/` folder that this script fills.

Usage (from the repository root):
  python3 docs/design-book/build_artifact.py --out <dir> [--branch <git-ref> ...]

Parts are taken from the working tree first. Each --branch adds the parts that
exist only on that branch (part sessions' PR branches), with the documents those
parts link to, read from that branch.
"""
import argparse, json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
BOOK = ROOT / 'docs' / 'design-book'
TEXT = ('.md', '.sql', '.json', '.jsonl', '.csv', '.py', '.rpy', '.txt', '.yaml', '.yml')
LINK = re.compile(r'\]\(([^)\s#]+)\)')


def git_show(ref, path):
    r = subprocess.run(['git', '-C', str(ROOT), 'show', f'{ref}:{path}'], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def git_ls(ref, prefix):
    r = subprocess.run(['git', '-C', str(ROOT), 'ls-tree', '--name-only', ref, prefix + '/'],
                       capture_output=True, text=True)
    return [l for l in r.stdout.splitlines() if l.endswith('.md')] if r.returncode == 0 else []


def links(text):
    return [l for l in LINK.findall(text) if not re.match(r'^(https?:|mailto:)', l)]


def resolve(base, href):
    parts = (href.lstrip('/') if href.startswith('/') else base + href).split('/')
    out = []
    for p in parts:
        if p == '..':
            out and out.pop()
        elif p not in ('', '.'):
            out.append(p)
    return '/'.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--branch', action='append', default=[])
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    (out / 'parts').mkdir(parents=True, exist_ok=True)

    sources = {}  # part id -> (bytes, ref or None)
    for f in sorted((BOOK / 'parts').glob('*.md')):
        sources[f.stem] = (f.read_bytes(), None)
    for ref in a.branch:
        for p in git_ls(ref, 'docs/design-book/parts'):
            pid = pathlib.PurePosixPath(p).stem
            if pid not in sources:
                data = git_show(ref, p)
                if data is not None:
                    sources[pid] = (data, ref)

    files = {}
    def slug(ref):
        return re.sub(r'[^A-Za-z0-9]+', '-', ref.split('/')[-1]).strip('-') if ref else 'base'

    def add_doc(path, ref, depth):
        key = f'repo/{slug(ref)}/' + path
        if key in files or not path.endswith(TEXT) or path.startswith('docs/design-book/'):
            return
        data = git_show(ref, path) if ref else None
        if data is None:
            fp = ROOT / path
            data = fp.read_bytes() if fp.is_file() else None
        if data is None:
            return
        dest = out / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        files[key] = str(dest)
        if depth < 1 and path.endswith('.md'):
            base = path.rsplit('/', 1)[0] + '/' if '/' in path else ''
            for l in links(data.decode('utf-8', 'replace')):
                add_doc(resolve(base, l), ref, depth + 1)

    for pid, (data, ref) in sources.items():
        text = data.decode('utf-8', 'replace')
        for l in links(text):
            add_doc(resolve('', l), ref, 0)
        # Each part reads the documents of its own branch: prefix links with that branch's folder.
        text = LINK.sub(lambda m: m.group(0) if re.match(r'^(https?:|mailto:)', m.group(1))
                        else f'](' + slug(ref) + '/' + resolve('', m.group(1)) + ')', text)
        dest = out / 'parts' / f'{pid}.md'
        dest.write_text(text, encoding='utf-8')
        files[f'parts/{pid}.md'] = str(dest)
    add_doc('docs/process/DESIGN_REVIEW_PROCESS.md', None, 0)
    page_footer_doc = 'base/docs/process/DESIGN_REVIEW_PROCESS.md'

    html = (BOOK / 'index.html').read_text(encoding='utf-8')
    head = html.split('<!--HEAD-START-->')[1].split('<!--HEAD-END-->')[0]
    page = html.split('<!--PAGE-START-->')[1].split('<!--PAGE-END-->')[0]
    head = head.replace('<meta name="doc-root" content="../../">', '<meta name="doc-root" content="repo/">')
    page = page.replace('href="docs/process/DESIGN_REVIEW_PROCESS.md"', f'href="{page_footer_doc}"')
    (out / 'index.html').write_text(head.strip() + '\n' + page.strip() + '\n', encoding='utf-8')
    (out / 'files.json').write_text(json.dumps(files, ensure_ascii=False, indent=1), encoding='utf-8')
    served = ('.md', '.json', '.csv', '.txt', '.html', '.css', '.js', '.svg', '.png')
    publish = [{'path': k} if k.endswith(served) else {'path': k, 'contentType': 'text/plain'} for k in sorted(files)]
    (out.parent / (out.name + '.publish.json')).write_text(json.dumps(publish, ensure_ascii=False), encoding='utf-8')
    print(f'parts={len(sources)} files={len(files)} -> {out}')


if __name__ == '__main__':
    sys.exit(main())
