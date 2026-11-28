"""The registration transaction: stage in a scratch copy, run the canonical writers there, diff, write all or none."""
import difflib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
SKIP_NAMES = {'.git', '__pycache__', '.claude', 'build', '.work', 'node_modules', '.DS_Store', '.pytest_cache'}
# Large asset folders: linked into the scratch copy, never copied, compared or written.
LINKED = ('renpy/phase3-year-runtime/game/images', 'renpy/phase3-year-runtime/game/fonts',
          'renpy/phase3-year-runtime/tests/screenshots')
# Pictures and video under the evidence folder are screenshots of past runs: no tool reads them, so a copy skips them.
SKIP_MEDIA_UNDER = 'renpy/phase3-year-runtime/evidence/'
MEDIA = ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.mp4', '.webm', '.ogg')
DIFF_LINES = 60          # unified-diff lines printed per file (the full change stays in the written files)


class RegisterError(Exception):
    """A registration stopped before anything was written (collision, missing prerequisite, failed check)."""


class Report:
    """What a registration did and what is left for a human: the checklist printed at the end."""

    def __init__(self):
        self.notes, self.todos, self.warnings, self.next_steps = [], [], [], []
        self.heroine = self.event = None

    def note(self, text):
        self.notes.append(text)

    def todo(self, text):
        self.todos.append(text)

    def warn(self, text):
        self.warnings.append(text)


class Change:
    def __init__(self, rel, old, new):
        self.rel, self.old, self.new = rel, old, new

    @property
    def kind(self):
        return 'added' if self.old is None else 'deleted' if self.new is None else 'modified'

    def text(self, data):
        try:
            return data.decode('utf-8').splitlines(keepends=True) if data is not None else []
        except UnicodeDecodeError:
            return None

    def diff(self, limit=DIFF_LINES):
        old, new = self.text(self.old), self.text(self.new)
        if old is None or new is None:
            return [f'Binary file {self.rel} {self.kind}']
        lines = list(difflib.unified_diff(old, new, 'a/' + self.rel, 'b/' + self.rel, n=1))
        if limit is not None and len(lines) > limit:
            added = sum(1 for l in lines if l.startswith('+') and not l.startswith('+++'))
            removed = sum(1 for l in lines if l.startswith('-') and not l.startswith('---'))
            lines = lines[:limit] + [f'... ({added} lines added, {removed} removed in {self.rel}; first {limit} diff lines shown)\n']
        return lines


def _walk(base):
    """Relative POSIX paths of the files under `base` that registration compares (no caches, no linked folders)."""
    out = []
    for dirpath, dirnames, filenames in os.walk(base):
        rel_dir = pathlib.PurePosixPath(pathlib.Path(dirpath).relative_to(base).as_posix())
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_NAMES and (rel_dir / d).as_posix() not in LINKED)
        for name in sorted(filenames):
            if name in SKIP_NAMES or name.endswith('.pyc'):
                continue
            rel = (rel_dir / name).as_posix() if str(rel_dir) != '.' else name
            if rel.startswith(SKIP_MEDIA_UNDER) and name.lower().endswith(MEDIA):
                continue
            out.append(rel)
    return out


class Scratch:
    """A scratch copy of the repository where a registration is staged and checked before it is written for real."""

    def __init__(self, source=ROOT, parent=None):
        self.source = pathlib.Path(source)
        self.root = pathlib.Path(tempfile.mkdtemp(prefix='register-', dir=parent))
        try:
            for rel in _walk(self.source):
                dest = self.root / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(self.source / rel, dest)
        except BaseException:
            shutil.rmtree(self.root, ignore_errors=True)   # a failed copy (full disk) leaves nothing behind
            raise
        for rel in LINKED:
            if (self.source / rel).is_dir():
                (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
                (self.root / rel).symlink_to((self.source / rel).resolve(), target_is_directory=True)
        self.base = {rel: self._stat(rel) for rel in _walk(self.root)}

    def _stat(self, rel):
        st = (self.root / rel).stat()
        return st.st_size, st.st_mtime_ns

    def path(self, rel):
        return self.root / rel

    def read_json(self, rel):
        return json.loads(self.path(rel).read_text(encoding='utf-8'))

    def write_json(self, rel, value, indent):
        self.path(rel).write_text(json.dumps(value, ensure_ascii=False, indent=indent) + '\n', encoding='utf-8')

    def jsonl(self, name):
        return [json.loads(l) for l in self.path(f'db/seed/{name}.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]

    def env(self):
        env = dict(os.environ, PYTHONPATH=str(self.root), PYTHONDONTWRITEBYTECODE='1')
        env.pop('MIYEONSI_SEED_AUTHORITY', None)
        return env

    def run(self, argv, cwd=None, timeout=900):
        """Run `python3 <argv>` inside the scratch copy. Returns (exit code, stdout, stderr)."""
        done = subprocess.run([sys.executable, *argv], cwd=self.root / (cwd or ''), env=self.env(),
                              capture_output=True, text=True, timeout=timeout)
        return done.returncode, done.stdout, done.stderr

    def changes(self):
        """Files that differ from the real repository, as Change rows (added, modified, deleted)."""
        now = set(_walk(self.root))
        out = []
        for rel in sorted(now):
            real = self.source / rel
            if rel in self.base and self._stat(rel) == self.base[rel]:
                continue
            new = (self.root / rel).read_bytes()
            old = real.read_bytes() if real.is_file() else None
            if old != new:
                out.append(Change(rel, old, new))
        for rel in sorted(set(self.base) - now):
            real = self.source / rel
            if real.is_file():
                out.append(Change(rel, real.read_bytes(), None))
        return out

    def close(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()


def write_changes(changes, target=ROOT):
    """Write every change into `target` atomically: stage next to each file, swap them in, roll back on any error."""
    target = pathlib.Path(target)
    staged, undo = {}, []
    try:
        for change in changes:
            dest = target / change.rel
            if change.new is None:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=dest.parent, prefix='.' + dest.name + '.', delete=False) as stream:
                stream.write(change.new)
                staged[change.rel] = pathlib.Path(stream.name)
        for change in changes:
            dest = target / change.rel
            undo.append((dest, dest.read_bytes() if dest.is_file() else None))
            if change.new is None:
                dest.unlink()
            else:
                os.replace(staged.pop(change.rel), dest)
    except Exception:
        for dest, old in reversed(undo):
            if old is None:
                dest.unlink(missing_ok=True)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(old)
        raise
    finally:
        for temp in staged.values():
            temp.unlink(missing_ok=True)


def group(changes):
    """Changed files grouped for the checklist."""
    areas = [('seed rows', 'db/seed/'), ('save compatibility', 'renpy/phase3-year-runtime/game/data/save_'),
             ('game export', 'renpy/phase3-year-runtime/game/'), ('event table and templates', 'docs/design/scene-fill/event-table'),
             ('lines and scenes', 'docs/design/scene-fill/'), ('relation source and registry', 'db/voice/'),
             ('persona and agent registry', 'db/personas/'), ('model context', 'docs/design/model-context/'),
             ('generated reports', 'docs/design/'), ('code and fixtures', 'db/')]
    out = {}
    for change in changes:
        for label, prefix in areas:
            if change.rel.startswith(prefix) or (label == 'persona and agent registry' and change.rel == 'db/agent_registry.json'):
                out.setdefault(label, []).append(change.rel)
                break
        else:
            out.setdefault('other', []).append(change.rel)
    return out
