"""One registration command for new heroines and new heroine events (Founder 2026-11-28).

  python3 -m db.tools.register heroine --member M17 --relation peer --place 도서관 --month 2024-05 [--dry-run]
  python3 -m db.tools.register event --heroine cast.13 --template heroine_short --date 2024-04-12 [--dry-run]
  python3 -m db.tools.register ids [--check]
  python3 -m db.tools.register compat

The command is one transaction. It stages the change in a scratch copy of the repository, runs the canonical
writers there (relgen seed rows, yeardb export, score table, model-context pack, persona digests, save-compat draft),
runs the pre-merge checks (`python3 -m db.tools.verify`) on the result, and only then writes the changed files into the
repository (all or none, with rollback). `--dry-run` stops before the write and prints the diff and the checklist.

Every ID is allocated and checked against every registry that holds IDs (db/seed, the event table, the relation
source, the agent registry, retired IDs); a collision stops the command before anything is staged.
"""
