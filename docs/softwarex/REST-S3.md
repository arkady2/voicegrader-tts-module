# REST and S3 integration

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

Local SQLite and archive storage remain available without S3.

S3 publication uses TTS_S3_ENABLED, S3_ENDPOINT, S3_ACCESS_KEY, S3_SECRET_KEY, S3_BUCKET, S3_REGION and TTS_S3_PREFIX.

The observed single-item object layout is:

    <prefix>/<job_id>/archive.zip
    <prefix>/<job_id>/manifest.json
    <prefix>/<job_id>/piper/file-000001/output.wav
    <prefix>/<job_id>/piper/file-000001/metadata.json

Failed S3 publication must not report a falsely completed job. Transactional rollback of partial uploads is not established.

The external verification harness checks SHA256 and binary equality.

## Security

REST has no application-level authentication.

Host-facing REST and n8n ports are bound to loopback by default.

Production exposure requires authentication, authorization, TLS and network controls.

Credentials must remain outside the repository.
