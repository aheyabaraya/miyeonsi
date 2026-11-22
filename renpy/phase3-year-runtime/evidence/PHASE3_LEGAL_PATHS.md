# Annual legal-path QA

Status: PASS. Reproduction: `python tests/phase3/test_year_paths.py`.

- 11 unittest methods; 0 failures; 0 errors.
- 70 completed fresh-start terminal paths, including all 24 cells of initial 0/30/40 × gt/gte × happy/hidden/bad/early-close.
- 39135 committed commands in completed terminal paths; 264903 counted path-audit assertions. Additional unittest assertions are not included in that assertion count.
- 129 locally completed legal choice suffixes covering 101 distinct authored choice options. These are not 97 independent whole-year runs.
- 1325 source event fields preserved exactly, 19 malformed catalogs rejected, and 27 atomic rejection probes.
- 113 conditional line IDs encountered; 82 exercised on both true and false paths. Remaining conditional combinations are not claimed exhaustive.
- Input hashes unchanged during execution: True.

The ending oracle is explicitly comparison B for development. No production MBTI axis, candidate comparison, casting, or new ending policy is approved by these tests. All terminal evidence starts at `new_run` and changes only through `execute`; deliberately damaged input fixtures are counted separately. Numerical schedules are read from the immutable authored MBTI budget evidence.

Native engine save/rollback/restart, packaging, publication, and every possible annual combination are outside this report. See `PHASE3_LEGAL_PATHS.json` for exact path records, failures, coverage, versions, and input hashes.
