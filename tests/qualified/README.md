# Qualified integration tests

## Active REST-V1 regression

`REST_TEST_URL=http://127.0.0.1:8080 python3 tests/qualified/rest-regression/regression_rest_v1.py`

Set the URL to an isolated running REST instance with a configured real Piper engine. This test submits jobs and validates WAV and ZIP integrity, invalid requests, replay, conflicts and isolation. Runtime qualification passed in A05-H-R2.

## Historical tests

Other preserved harnesses originate from earlier S3-V1 qualification. They are historical evidence and are not the active REST-V1 regression suite. Some require object storage or private fixtures. Their original source hashes are retained.
