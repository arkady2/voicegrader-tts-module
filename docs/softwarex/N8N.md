# n8n scope

RLHF calls REST directly; no new n8n qualification for authenticated integration. Standalone workflows need separate token configuration and qualification.

## Historical standalone documentation

# n8n integration

## Direct engine workflow

`orchestration/n8n/workflow-four-real-tts-cli.json` invokes four engine HTTP endpoints. Historical laboratory addresses must be adapted to the deployment. Real execution received binary data from all four engines. This workflow does not independently validate WAV structure.

## REST workflow

`orchestration/n8n/workflow-rest-v1.json` submits asynchronous jobs, polls status and downloads the ZIP archive. The default internal endpoint is http://ttscompare-rest:8000. Qualification verified binary archive integrity using the REST and Piper services.

Both integration paths passed on the qualification host. No object storage service is required.
