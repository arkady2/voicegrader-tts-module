import base64
import hashlib
import io
import json
import os
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import boto3
from botocore.config import Config

root = Path("/evidence")
bucket = os.environ["BUCKET"]
prefix = os.environ["PREFIX"]

s3 = boto3.client(
    "s3",
    endpoint_url="http://minio:9000",
    aws_access_key_id=os.environ["ACCESS"],
    aws_secret_access_key=os.environ["SECRET"],
    region_name="us-east-1",
    config=Config(
        connect_timeout=3,
        read_timeout=5,
        retries={"max_attempts": 0},
        s3={"addressing_style": "path"}
    )
)

base = "http://ttscompare-rest:8000"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def inventory():
    keys = []
    paginator = s3.get_paginator("list_objects_v2")

    for page in paginator.paginate(Bucket=bucket):
        keys.extend(
            item["Key"]
            for item in page.get("Contents", [])
        )

    return sorted(keys)

def get_object(key):
    return s3.get_object(
        Bucket=bucket,
        Key=key
    )["Body"].read()

def read_execution(path):
    raw = path.read_text()
    decoder = json.JSONDecoder()

    for index, char in enumerate(raw):
        if char != "{":
            continue

        try:
            candidate, _ = decoder.raw_decode(raw[index:])
        except json.JSONDecodeError:
            continue

        if not isinstance(candidate, dict):
            continue

        data = candidate.get("data", {})

        if not isinstance(data, dict):
            continue

        result = data.get("resultData", {})

        if isinstance(result, dict) and "runData" in result:
            assert not result.get("error"), result.get("error")
            return result["runData"]

    raise AssertionError("Missing n8n execution result")

def node_json(data, name):
    return data[name][-1]["data"]["main"][0][0]["json"]

if sys.argv[1] == "setup":
    for attempt in range(60):
        try:
            s3.list_buckets()

            with urllib.request.urlopen(
                base + "/health", timeout=3
            ) as response:
                assert response.status == 200

            break
        except Exception:
            time.sleep(1)
    else:
        raise RuntimeError("Services not ready")

    s3.create_bucket(Bucket=bucket)

    assert inventory() == []

    print("PASS: REST and empty MinIO bucket ready")
    sys.exit(0)

case = sys.argv[1]

data = read_execution(
    root / f"{case}-execution.log"
)

config = node_json(data, "Configuration")
result = node_json(data, "Verify binary")

request_id = config["request"]["request_id"]
job_id = result["job_id"]

assert request_id.startswith("ttscompare-")
assert result["request_id"] == request_id
assert result["status"] == "completed"

archive = base64.b64decode(
    result["archive_base64"],
    validate=True
)

assert len(archive) == result["byte_size"]
assert sha(archive) == result["sha256"]

with urllib.request.urlopen(
    base + f"/v1/results/{job_id}/archive",
    timeout=30
) as response:
    assert response.read() == archive

fixture = (root / "fixture-piper.wav").read_bytes()

with zipfile.ZipFile(io.BytesIO(archive)) as z:
    assert z.testzip() is None

    wavs = [
        name for name in z.namelist()
        if name.endswith(".wav")
    ]

    assert len(wavs) == 1
    assert z.read(wavs[0]) == fixture

    manifest = json.loads(z.read("manifest.json"))
    assert manifest["job_id"] == job_id

job_prefix = f"{prefix}/{job_id}/"

keys = [
    key for key in inventory()
    if key.startswith(job_prefix)
]

expected = {
    job_prefix + "archive.zip",
    job_prefix + "manifest.json",
    job_prefix + "piper/file-000001/output.wav",
    job_prefix + "piper/file-000001/metadata.json"
}

assert set(keys) == expected, keys

objects = {
    key: get_object(key)
    for key in keys
}

assert objects[job_prefix + "archive.zip"] == archive

assert (
    objects[job_prefix + "piper/file-000001/output.wav"]
    == fixture
)

s3_manifest = json.loads(
    objects[job_prefix + "manifest.json"]
)

metadata = json.loads(
    objects[job_prefix + "piper/file-000001/metadata.json"]
)

assert s3_manifest["job_id"] == job_id
assert metadata["job_id"] == job_id
assert metadata["sha256"] == sha(fixture)
assert metadata["bytes"] == len(fixture)

record = {
    "case": case,
    "request_id": request_id,
    "job_id": job_id,
    "archive_bytes": len(archive),
    "archive_sha256": sha(archive),
    "wav_sha256": sha(fixture),
    "objects": {
        key: sha(value)
        for key, value in objects.items()
    }
}

(root / f"{case}-archive.zip").write_bytes(archive)

(root / f"{case}-result.json").write_text(
    json.dumps(record, indent=2) + "\n"
)

(root / f"{case}-s3-manifest.json").write_text(
    json.dumps(s3_manifest, indent=2) + "\n"
)

(root / f"{case}-s3-metadata.json").write_text(
    json.dumps(metadata, indent=2) + "\n"
)

if case == "run1":
    assert len(inventory()) == 4

elif case == "run2":
    previous = json.loads(
        (root / "run1-result.json").read_text()
    )

    assert previous["request_id"] != request_id
    assert previous["job_id"] != job_id
    assert len(inventory()) == 8

    for key, digest in previous["objects"].items():
        assert sha(get_object(key)) == digest

    print("PASS: independent automatic request IDs")
    print("PASS: independent job IDs")
    print("PASS: previous S3 data unchanged")
    print("PASS: eight isolated S3 objects")

print("PASS:", case)
print(json.dumps(record, indent=2))
