import os
import sys
import json
import time
import base64
import hashlib
import io
import zipfile
import urllib.request

from pathlib import Path

import boto3
from botocore.config import Config

out = Path("/evidence")
bucket = os.environ["BUCKET"]
prefix = os.environ["PREFIX"]

s3 = boto3.client(
    "s3",
    endpoint_url="http://minio:9000",
    aws_access_key_id=os.environ["ACCESS"],
    aws_secret_access_key=os.environ["SECRET"],
    region_name="us-east-1",
    config=Config(
        signature_version="s3v4",
        connect_timeout=3,
        read_timeout=5,
        retries={"max_attempts": 1},
        s3={"addressing_style": "path"}
    )
)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def save(name, value):
    (out / name).write_text(
        json.dumps(value, indent=2)
    )

def inventory():
    return sorted(
        item["Key"]
        for page in s3.get_paginator(
            "list_objects_v2"
        ).paginate(Bucket=bucket)
        for item in page.get("Contents", [])
    )

def get(key):
    return s3.get_object(
        Bucket=bucket, Key=key
    )["Body"].read()

def snapshot():
    return {
        key: sha(get(key))
        for key in inventory()
    }

def extract(name):
    raw = (out / f"{name}-execution.log").read_text(
        errors="replace"
    )

    decoder = json.JSONDecoder()
    candidates = []

    for i, char in enumerate(raw):
        if char != "{":
            continue

        try:
            value, _ = decoder.raw_decode(raw[i:])
        except ValueError:
            continue

        if (
            isinstance(value, dict)
            and "archive_base64" in value
            and "job_id" in value
            and "sha256" in value
        ):
            candidates.append(value)

    assert candidates, f"No n8n binary result: {name}"
    return candidates[-1]

def verify(name, mode):
    result = extract(name)

    assert result["status"] == "completed"

    jid = result["job_id"]

    binary = base64.b64decode(
        result.pop("archive_base64"),
        validate=True
    )

    assert sha(binary) == result["sha256"]
    assert len(binary) == result["byte_size"]

    url = (
        f"http://rest-{mode}:8000"
        f"/v1/results/{jid}/archive"
    )

    with urllib.request.urlopen(url, timeout=20) as r:
        rest_zip = r.read()

    assert binary == rest_zip

    with zipfile.ZipFile(io.BytesIO(binary)) as z:
        assert z.testzip() is None

        manifest = json.loads(z.read("manifest.json"))
        assert manifest["job_id"] == jid

        wavs = [
            z.read(k) for k in z.namelist()
            if k.lower().endswith(".wav")
        ]

        assert len(wavs) == 1
        assert wavs[0] == (
            out / "fixture-piper.wav"
        ).read_bytes()

    keys = [
        key for key in inventory()
        if key.startswith(f"{prefix}/{jid}/")
    ]

    if mode == "off":
        assert not keys, keys
        assert not inventory(), inventory()
    else:
        expected = {
            f"{prefix}/{jid}/archive.zip",
            f"{prefix}/{jid}/manifest.json",
            f"{prefix}/{jid}/piper/file-000001/output.wav",
            f"{prefix}/{jid}/piper/file-000001/metadata.json"
        }

        assert set(keys) == expected, keys

        assert get(
            f"{prefix}/{jid}/archive.zip"
        ) == binary

        assert get(
            f"{prefix}/{jid}/piper/file-000001/output.wav"
        ) == wavs[0]

        metadata = json.loads(get(
            f"{prefix}/{jid}/piper/file-000001/metadata.json"
        ))

        assert metadata["job_id"] == jid
        assert metadata["sha256"] == sha(wavs[0])

        s3_manifest = json.loads(get(
            f"{prefix}/{jid}/manifest.json"
        ))

        assert s3_manifest["job_id"] == jid

        save(f"{name}-s3-manifest.json", s3_manifest)
        save(f"{name}-s3-metadata.json", metadata)

    (out / f"{name}-archive.zip").write_bytes(binary)
    save(f"{name}-result.json", result)

    print(
        "PASS:", name,
        "| job:", jid,
        "| bytes:", len(binary),
        "| S3 objects:", len(keys),
        flush=True
    )

    return jid

action = sys.argv[1]

if action == "setup":
    for _ in range(90):
        try:
            s3.list_buckets()
            break
        except Exception:
            time.sleep(1)
    else:
        raise RuntimeError("MinIO not ready")

    s3.create_bucket(Bucket=bucket)
    assert inventory() == []

    for mode in ("off", "on", "failure"):
        for _ in range(90):
            try:
                with urllib.request.urlopen(
                    f"http://rest-{mode}:8000/health",
                    timeout=3
                ) as r:
                    assert r.status == 200
                break
            except Exception:
                time.sleep(1)
        else:
            raise RuntimeError(f"REST not ready: {mode}")

    print("PASS: MinIO and all REST variants ready")

elif action == "off":
    verify("a06off", "off")

elif action == "on":
    verify("a06on", "on")
    save("snapshot-on.json", snapshot())

elif action == "replay":
    jid = verify("a06replay", "on")

    original = json.loads(
        (out / "a06on-result.json").read_text()
    )

    assert jid == original["job_id"]

    assert snapshot() == json.loads(
        (out / "snapshot-on.json").read_text()
    )

    print("PASS: n8n replay idempotency")

elif action == "isolation":
    jid = verify("a06isolation", "on")

    original = json.loads(
        (out / "a06on-result.json").read_text()
    )

    assert jid != original["job_id"]

    before = json.loads(
        (out / "snapshot-on.json").read_text()
    )

    after = snapshot()

    assert len(after) == len(before) + 4

    for key, digest in before.items():
        assert after[key] == digest

    save("snapshot-isolation.json", after)

    print("PASS: isolated job and unchanged previous data")

elif action == "failure":
    log = (
        out / "a06failure-execution.log"
    ).read_text(errors="replace")

    assert "TTS_JOB_FAILED:" in log

    assert snapshot() == json.loads(
        (out / "snapshot-isolation.json").read_text()
    )

    print("PASS: n8n detected publication failure")
    print("PASS: previous S3 objects unchanged")

else:
    raise RuntimeError(f"Unknown action: {action}")
