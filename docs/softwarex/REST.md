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

## Security

The REST API has no application-level authentication. Restrict network access and provide appropriate authentication and TLS before external exposure.
