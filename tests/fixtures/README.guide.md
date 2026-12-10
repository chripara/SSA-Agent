responses/succeeded-minimal.json: a valid succeeded response with two scenes; contracts/img-engine-generate-request.schema.json: img-engine GenerateRequest schema generated at commit e4961fa (US-SSA-E05-S01).

requests/valid-minimal.json: one valid request per SRS-A §7.1; the rejection cases are derived from it inside tests/test_request.py (US-SSA-E02-S01).

scripts/ref-01.txt: reference script written for this project (three places); requests/ref-01.json wraps it in a valid request; scripts/ref-01.model-answer.json is a hand-written model answer used by the fake model (US-SSA-E01-S01; shape changed to scene starts by US-SSA-E03-S01), with a blank character, a duplicate character, an empty prompt, a duplicate start and an out-of-range start on purpose.

scripts/annotated/: five short scripts (location, characters, action, no-change, mixed) with expected scene starts in expected.json, tolerance +/-1 sentence (US-SSA-E03-S02).

scripts/long-7500.txt: deterministic 7,536-word English script (64 scenes with sluglines), rebuilt by tools/make_long_script.py (US-SSA-E02-S02).
