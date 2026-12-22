# VoiceGrader integration compatibility

## Supported standalone contract

S3-V1 preserves the asynchronous REST job interface,
WAV generation, ZIP result retrieval and optional S3
publication.

## Parent application requirements

The VoiceGrader local provider requires additional
authentication and result-validation behavior.

| Requirement | Standalone S3-V1 |
|---|---|
| Asynchronous REST jobs | Supported |
| ZIP result retrieval | Supported |
| Bearer bridge authentication | Not implemented |
| Uniform voice_used confirmation | Requires integration |
| Explicit demo_mode false | Requires integration |
| Reference WAV SHA256 | Requires integration |
| OmniVoice ref_text_provided | Requires integration |
| Dynamic asset readiness | Requires integration |
| Central REST S3 publication | Supported |
| Portable n8n workflow | Supported |
| OmniVoice runtime ASR prevention | Supported |

S3-V1 is not a drop-in replacement for the current
authenticated parent VoiceGrader deployment.

The standalone REST service must not be exposed to
untrusted networks without suitable access controls.

## Integration precautions

Preserve the S3 publication lifecycle, reference
transcript validation, ASR prevention and generation
metrics when incorporating coordinator changes.

Authentication changes require corresponding client
and n8n workflow updates.

Engine response validation changes require coordinated
updates to engine services and REST adapters.

Any integrated version requires separate qualification.

## Qualification boundaries

Technical qualification was completed on the original
qualification host. Fresh-host model acquisition,
independent external deployment, bitwise build
reproducibility and final licensing review remain open.

See research/s3-v1/A07-CLOSURE.json and
research/s3-v1/final-qualification/.
