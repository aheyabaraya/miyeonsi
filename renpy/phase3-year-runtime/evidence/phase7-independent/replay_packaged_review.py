from pathlib import Path
import tempfile, shutil, subprocess, sys
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
with tempfile.TemporaryDirectory(prefix="miyeonsi-independent-") as folder:
    base=Path(folder)
    target=base/"production-work/phase7-all-event-modules/loomhq-miyeonsi-game"
    target.parent.mkdir(parents=True)
    target.symlink_to(REPO, target_is_directory=True)
    notes=base/"next-step-planning"
    notes.mkdir()
    for name in ("independent_phase7_review.py","recover_mbti_matrix.py"):
        shutil.copy2(HERE/name,notes/name)
    for name in ("recover_mbti_matrix.py","independent_phase7_review.py"):
        subprocess.run([sys.executable,str(notes/name)],cwd=base,check=True)
