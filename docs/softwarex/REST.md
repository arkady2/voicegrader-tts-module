# REST API

## Endpoints

| Method | Path |
|---|---|
| GET | /health |
| GET | /v1/capabilities |
| POST | /v1/jobs |
| GET | /v1/jobs/{job_id} |
| GET | /v1/results/{job_id}/archive |

Submit a job, poll its status and retrieve the archive when ready.

Supported output is Polish speech in WAV format, packaged as ZIP.

Configured real-engine requests are limited to one item per engine and 280 characters per item.

Terminal states are completed, completed_with_failures and failed.

Identical request IDs and payloads return the existing job. Different payloads using the same ID produce a conflict.

## Storage

SQLite stores job metadata and submitted text. ZIP archives are stored locally and downloaded through REST. Archive expiry is enforced by the API; automatic physical deletion is not established.

## Security and integration

When VOICEGRADER_BRIDGE_TOKEN_FILE is configured, protected endpoints require Bearer authentication. Health is public. Invalid configured token file: 503; missing or wrong request token: 401. With no variable configured, standalone use has no application-level authentication. Restrict exposure and use TLS.

Relative archive URL; parent http://tts-api:8080. Successful real items carry voice_used, real_tts and demo_mode=false. Cloned voices include reference hash; OmniVoice includes ref_text_provided.
