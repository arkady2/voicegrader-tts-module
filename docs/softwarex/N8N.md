# n8n scope

RLHF calls REST directly; no new n8n qualification for authenticated integration. Standalone workflows need separate token configuration and qualification.

## Historical standalone documentation

# n8n integration

The original workflow-four-real-tts-cli.json directly invokes four engine endpoints and retains historical laboratory addresses.

The portable workflow-rest-s3.json submits REST jobs, polls status, handles terminal failures and downloads the archive.

Its default REST endpoint is http://ttscompare-rest:8000.

The Configuration node controls the endpoint, request ID, language, formats and synthesis items.

Empty request IDs are generated automatically. Explicit IDs support intentional replay.

The REST service handles optional S3 publication. The workflow does not require S3 credentials.

Qualification used n8n 2.26.5.

The workflow checks archive byte length internally. External verification checks SHA256 and S3 equality.

Two portable executions using stored WAV fixtures passed. A subsequent real portable execution using six clean-built images also passed, covering all four TTS engines, ten MinIO objects and binary archive equality. The final qualification used n8n 2.26.5.
