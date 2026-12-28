# Historical standalone S3 deployment

See [current installation](../docs/softwarex/INSTALLATION.md).

# TTSCompare S3 V1 portable deployment

The base Compose configuration includes CPU Piper and REST.
Add one or more GPU overlays to enable additional engines.

| Compose file | Component |
|---|---|
| compose.s3-v1.yaml | Piper and REST |
| compose.s3-v1.xtts.yaml | XTTS |
| compose.s3-v1.chatterbox.yaml | Chatterbox |
| compose.s3-v1.omnivoice.yaml | OmniVoice |
| compose.s3-v1.s3.yaml | Local MinIO and bucket initialization |
| compose.s3-v1.n8n.yaml | n8n |

Build definitions use repository source and public upstream base images,
not historical TASK application images.

Copy deployment/s3-v1.env.example to a private configuration file outside
the repository. Set the required model paths, GPU device, and credentials.

Before starting services, verify model assets:

    python3 tools/prepare_s3_assets.py verify

Explicit model fetching is available through the fetch action.
It requires huggingface_hub, the applicable third-party model terms,
network access to Hugging Face, and sufficient disk space.


Fetching XTTS requires explicit --xtts-terms-reviewed.
No license acceptance marker is automatically created.

GPU engines use offline runtime configuration.
Model repositories and revisions are controlled by their manifests.
Changing model revisions requires renewed compatibility verification.

The S3 overlay creates a bucket only in its project-local MinIO service.
The base configuration can instead use an independently configured S3
endpoint. It does not initialize an external bucket.

The host REST and n8n ports are bound to loopback.
When VOICEGRADER_BRIDGE_TOKEN_FILE is configured, protected endpoints require Bearer authentication. Health is public. Invalid configured token file: 503; missing or wrong request token: 401. With no variable configured, standalone use has no application-level authentication. Restrict exposure and use TLS.

The n8n workflow is available at:

    /workflows/workflow-rest-s3.json

The workflow uses the internal REST service address by default.
Import it into the new n8n instance.

Build the selected Compose services explicitly before starting them.
These configurations have passed clean-build and real runtime qualification on the qualification host. Six local release image tags identify the qualified images. Independent fresh-host deployment and model acquisition remain unverified. See [final qualification](../research/s3-v1/final-qualification/README.md).

The observed runtime inventory and direct dependency constraints are
not a complete transitive dependency lock or wheel-hash lock.

### OmniVoice reference conditioning

OmniVoice uses a reference recording and its matching transcript supplied at startup. The default transcript is mounted at `/voices/Arek.ref.txt`. The host path can be configured using `TTS_REFERENCE_TEXT`. Automatic transcription and ASR model loading are disabled. No Whisper weights are required or downloaded. Custom reference recordings require their own matching transcript.
