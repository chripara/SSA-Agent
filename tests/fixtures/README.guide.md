responses/succeeded-minimal.json: a valid succeeded response with two scenes; contracts/img-engine-generate-request.schema.json: img-engine GenerateRequest schema generated at commit e4961fa (US-SSA-E05-S01).

requests/valid-minimal.json: one valid request per SRS-A §7.1; the rejection cases are derived from it inside tests/test_request.py (US-SSA-E02-S01).

scripts/ref-01.txt: reference script written for this project (three places); requests/ref-01.json wraps it in a valid request; scripts/ref-01.model-answer.json is a hand-written model answer used by the fake model, with a blank character, a duplicate and an empty prompt on purpose (US-SSA-E01-S01).

>>> STORY-GUIDE  later stories
Purpose:       scripts/annotated/ (E03-S02), scripts/long-7500.txt (E02-S02).
<<< STORY-GUIDE
