# Mouth fix native verification

RenPy8.5.3.26051504, Linux SDL dummy/software renderer. Five integrated tests PASS: real Character say lifecycle, real-say reduced motion, speaker identity/idle/reduced behavior, held-input release gate, choice/agenda/save/load smoke. Two isolated delivery capture tests PASS. Lint clean. All runtime source and asset hashes match tested snapshot.

9.8-second video uses46 actual frames at recorded timestamps. No interpolation, audio or phoneme lip sync. Actual story_character callback renders a QA presentation line: reveal completes at4.38s,114 subsequent idle render samples keep mouth stopped. Integrated run records one blink+talk overlap; separate delivery recording has blinking but no simultaneous sampled overlap. Do not claim every blink overlapped with speech.

Early diagnostics omitted native_common setup/teardown and left engine running after testcase summary; those process exits are not counted as passed regression runs. Final runs use full common harness and exit0. Reduced capture uses separate frame directory to avoid replacing normal capture frames.

No Windows/macOS execution, physical window/GPU/controller/audio testing. Newly named0.5.0-motionfix PC/Mac packages rebuilt. Exact packaged Linux runtime4/4 smoke tests PASS; Windows/macOS execution remains NOT_RUN. Old Phase5 packages are superseded.
