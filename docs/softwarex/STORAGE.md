# Storage

SQLite retains text and metadata; REST delivers WAV in ZIP with manifest. Download expiry: 24 hours; physical deletion not established.

MinIO adds four objects per successful single-item job: archive.zip, manifest.json, engine/file-000001/output.wav and metadata.json under prefix/job ID. Four jobs: 16 verified objects, binary equality with REST. Partial uploads may remain. MinIO-tested S3 compatibility, not certification of every AWS S3 API. Keep credentials outside Git.
