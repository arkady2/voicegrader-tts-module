# Integration qualification

REST-V1-RLHF: four real jobs through the unchanged RLHF LocalProvider; 0 S3 objects verified. Parent Compose merge verified. Full live parent deployment, fresh-host asset acquisition and clean full-source integration rebuild NOT verified. License review deferred.

Original external harness and private fixtures not distributed. [Evidence](../../research/rlhf-compat/qualification.json).

## Historical standalone documentation

# Qualified integration tests

## Active REST-V1 regression

`REST_TEST_URL=http://127.0.0.1:8080 python3 tests/qualified/rest-regression/regression_rest_v1.py`

Set the URL to an isolated running REST instance with a configured real Piper engine. This test submits jobs and validates WAV and ZIP integrity, invalid requests, replay, conflicts and isolation. Runtime qualification passed in A05-H-R2.

## Historical tests

Other preserved harnesses originate from earlier S3-V1 qualification. They are historical evidence and are not the active REST-V1 regression suite. Some require object storage or private fixtures. Their original source hashes are retained.
