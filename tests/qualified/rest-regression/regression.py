import os
import io
import json
import time
import hashlib
import urllib.request
import urllib.error
import zipfile
import wave
import boto3

from pathlib import Path
from botocore.config import Config

OUT = Path("/a05")
RESULTS = []

def sha(data):
    return hashlib.sha256(data).hexdigest()

def save(name, value):
    (OUT / name).write_text(
        json.dumps(value, indent=2, ensure_ascii=False)
    )

def check(condition, message):
    if not condition:
        raise AssertionError(message)

def test(number, name, fn):
    try:
        fn()
        result = "PASS"
        detail = ""
    except Exception as exc:
        result = "FAIL"
        detail = f"{type(exc).__name__}: {exc}"

    RESULTS.append({
        "id": number,
        "name": name,
        "result": result,
        "detail": detail
    })

    print(number, result, name, detail, flush=True)
    save("regression-results.json", RESULTS)

def request(service, path, body=None):
    url = f"http://{service}:8000{path}"

    data = None if body is None else json.dumps(body).encode()

    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()

def json_request(service, path, body=None):
    code, raw = request(service, path, body)
    return code, json.loads(raw)

def ready(service):
    for _ in range(90):
        try:
            code, _ = request(service, "/health")
            if code == 200:
                return
        except Exception:
            pass
        time.sleep(1)

    raise RuntimeError(f"REST not ready: {service}")

def payload(name, text=None):
    return {
        "request_id": name,
        "language": "pl",
        "audio_format": "wav",
        "archive_format": "zip",
        "items": [{
            "item_id": "item-001",
            "engine": "piper",
            "voice_id": "pl_PL-gosia-medium",
            "text": text or f"Test regresji {name}."
        }]
    }

def submit(service, body):
    code, result = json_request(
        service, "/v1/jobs", body
    )

    check(code == 202, f"POST returned {code}: {result}")
    check(bool(result.get("job_id")), "Missing job_id")

    return result["job_id"]

def wait(service, jid, name):
    history = []
    deadline = time.monotonic() + 180

    while time.monotonic() < deadline:
        code, result = json_request(
            service, f"/v1/jobs/{jid}"
        )

        check(code == 200, f"Status HTTP {code}")

        history.append(result)
        save(f"{name}-history.json", history)

        if result["status"] in (
            "completed",
            "completed_with_failures",
            "failed"
        ):
            save(f"{name}-status.json", result)
            return result

        time.sleep(0.5)

    raise TimeoutError(f"Job timeout: {jid}")

def archive(service, jid, status, name):
    code, data = request(
        service, f"/v1/results/{jid}/archive"
    )

    check(code == 200, f"Archive HTTP {code}")
    check(status["sha256"] == sha(data), "ZIP SHA mismatch")
    check(status["byte_size"] == len(data), "ZIP size mismatch")

    (OUT / f"{name}.zip").write_bytes(data)

    with zipfile.ZipFile(io.BytesIO(data)) as z:
        check(z.testzip() is None, "ZIP CRC failure")

        manifest = json.loads(z.read("manifest.json"))

        check(manifest["job_id"] == jid, "Wrong manifest job_id")
        check(
            manifest["request_id"] == status["request_id"],
            "Wrong manifest request_id"
        )

        wavs = {
            key: z.read(key)
            for key in z.namelist()
            if key.lower().endswith(".wav")
        }

        check(len(wavs) == 1, "Expected exactly one WAV")

        for key, wav in wavs.items():
            with wave.open(io.BytesIO(wav), "rb") as w:
                check(w.getnframes() > 0, "Empty WAV")

            check(
                sha(wav) == sha(
                    (OUT / "fixture-piper.wav").read_bytes()
                ),
                "Unexpected WAV bytes"
            )

        save(f"{name}-manifest.json", manifest)

    return data, manifest, wavs

def client():
    return boto3.client(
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

S3 = client()
BUCKET = os.environ["BUCKET"]

def objects():
    paginator = S3.get_paginator("list_objects_v2")

    return sorted(
        obj["Key"]
        for page in paginator.paginate(Bucket=BUCKET)
        for obj in page.get("Contents", [])
    )

def read_object(key):
    return S3.get_object(
        Bucket=BUCKET,
        Key=key
    )["Body"].read()

def setup():
    for _ in range(60):
        try:
            S3.list_buckets()
            break
        except Exception:
            time.sleep(1)
    else:
        raise RuntimeError("MinIO not ready")

    S3.create_bucket(Bucket=BUCKET)
    S3.head_bucket(Bucket=BUCKET)

    check(objects() == [], "Bucket is not empty")

    for service in (
        "rest-off",
        "rest-on",
        "rest-down",
        "rest-auth",
        "rest-bucket",
        "rest-engine"
    ):
        ready(service)

    print("PASS: all isolated services ready", flush=True)

STATE = {}
FAILURE_STATES = {}

def disabled():
    before = objects()

    jid = submit("rest-off", payload("disabled"))
    status = wait("rest-off", jid, "disabled")

    check(status["status"] == "completed", str(status))
    archive("rest-off", jid, status, "disabled")

    check(objects() == before, "S3 changed while disabled")

def enabled():
    jid = submit("rest-on", payload("enabled"))
    status = wait("rest-on", jid, "enabled")

    check(status["status"] == "completed", str(status))
    check(status["successful_items"] == 1, "Wrong success count")

    data, manifest, wavs = archive(
        "rest-on", jid, status, "enabled"
    )

    keys = [key for key in objects() if jid in key]

    check(len(keys) == 4, f"Expected four S3 objects: {keys}")

    STATE.update(
        jid=jid,
        status=status,
        data=data,
        manifest=manifest,
        wavs=wavs,
        keys=keys
    )

    save("enabled-s3-inventory.json", keys)

def storage_failure(service, name):
    before = objects()

    jid = submit(service, payload(name))
    status = wait(service, jid, name)

    FAILURE_STATES[name] = status

    check(status["status"] == "failed", str(status))
    check(not status.get("archive_url"), "Archive URL exposed")
    check(not status.get("sha256"), "Success SHA exposed")

    code, _ = request(
        service, f"/v1/results/{jid}/archive"
    )

    check(code == 409, f"Unexpected archive HTTP {code}")
    check(objects() == before, "Unexpected S3 objects")

def no_false_completed():
    check(
        set(FAILURE_STATES) == {
            "minio-unavailable",
            "invalid-credentials",
            "missing-bucket"
        },
        "Not all failure scenarios executed"
    )

    for name, status in FAILURE_STATES.items():
        check(
            status["status"] == "failed",
            f"False completed: {name}"
        )

        history = json.loads(
            (OUT / f"{name}-history.json").read_text()
        )

        check(
            all(
                row["status"] not in (
                    "completed",
                    "completed_with_failures"
                )
                for row in history
            ),
            f"Premature completion: {name}"
        )

def idempotency():
    jid = STATE["jid"]
    before = objects()
    hashes = {key: sha(read_object(key)) for key in before}

    for _ in range(3):
        repeated = submit("rest-on", payload("enabled"))
        check(repeated == jid, "New job created on replay")

    code, result = json_request(
        "rest-on",
        "/v1/jobs",
        payload("enabled", "Different payload.")
    )

    check(code == 409, f"Conflict HTTP {code}")
    check(
        result["error"]["code"] == "request_id_conflict",
        str(result)
    )

    check(objects() == before, "Object inventory changed")

    for key in before:
        check(
            sha(read_object(key)) == hashes[key],
            f"Object modified: {key}"
        )

def isolation():
    original = STATE["jid"]
    before = objects()
    hashes = {key: sha(read_object(key)) for key in before}

    jid = submit("rest-on", payload("isolation"))
    check(jid != original, "Job ID collision")

    status = wait("rest-on", jid, "isolation")
    check(status["status"] == "completed", str(status))

    archive("rest-on", jid, status, "isolation")

    new_keys = set(objects()) - set(before)

    check(len(new_keys) == 4, str(new_keys))
    check(all(jid in key for key in new_keys), str(new_keys))

    for key in before:
        check(
            sha(read_object(key)) == hashes[key],
            f"Previous job modified: {key}"
        )

def engine_failure():
    jid = submit(
        "rest-engine", payload("engine-unavailable")
    )

    status = wait(
        "rest-engine", jid, "engine-unavailable"
    )

    check(status["status"] == "failed", str(status))
    check(status["successful_items"] == 0, str(status))
    check(status["failed_items"] == 1, str(status))

    keys = [key for key in objects() if jid in key]

    check(
        not any(key.lower().endswith(".wav") for key in keys),
        "WAV published for failed engine"
    )

def integrity():
    keys = STATE["keys"]

    archives = [
        key for key in keys if key.lower().endswith(".zip")
    ]

    wavs = [
        key for key in keys if key.lower().endswith(".wav")
    ]

    check(len(archives) == 1, str(archives))
    check(len(wavs) == 1, str(wavs))

    s3_zip = read_object(archives[0])
    s3_wav = read_object(wavs[0])

    check(s3_zip == STATE["data"], "REST/S3 ZIP mismatch")

    check(
        s3_wav == next(iter(STATE["wavs"].values())),
        "REST/S3 WAV mismatch"
    )

    (OUT / "s3-archive.zip").write_bytes(s3_zip)
    (OUT / "s3-piper.wav").write_bytes(s3_wav)

    json_keys = [
        key for key in keys if key.lower().endswith(".json")
    ]

    check(len(json_keys) == 2, str(json_keys))

    for i, key in enumerate(json_keys):
        data = json.loads(read_object(key))
        save(f"s3-json-{i}.json", data)

    save("integrity.json", {
        "archive_sha256": sha(s3_zip),
        "wav_sha256": sha(s3_wav),
        "binary_zip_match": True,
        "binary_wav_match": True
    })

def rest_contract():
    code, capabilities = json_request(
        "rest-on", "/v1/capabilities"
    )

    check(code == 200, f"Capabilities HTTP {code}")
    save("capabilities.json", capabilities)

    code, result = json_request(
        "rest-on", "/v1/jobs/nonexistent-a05"
    )

    check(code == 404, str(result))
    check(result["error"]["code"] == "unknown_job", str(result))

    bad = payload("invalid-format")
    bad["audio_format"] = "mp3"

    code, result = json_request(
        "rest-on", "/v1/jobs", bad
    )

    check(code == 422, str(result))
    check(
        result["error"]["code"] == "unsupported_format",
        str(result)
    )

    check(
        {"code", "message", "retryable"}
        <= set(result["error"]),
        "REST error schema changed"
    )

    bad = payload("duplicate-item")
    bad["items"].append(dict(bad["items"][0]))

    code, result = json_request(
        "rest-on", "/v1/jobs", bad
    )

    check(code == 422, str(result))

    status = STATE["status"]

    required = {
        "job_id", "request_id", "status",
        "total_items", "processed_items",
        "successful_items", "failed_items",
        "archive_url", "archive_format",
        "byte_size", "sha256", "created_at",
        "ready_at", "expires_at"
    }

    check(required <= set(status), "REST status schema changed")

setup()

test("A05-01", "S3 disabled", disabled)
test("A05-02", "S3 enabled", enabled)

test(
    "A05-03", "MinIO unavailable",
    lambda: storage_failure("rest-down", "minio-unavailable")
)

test(
    "A05-04", "Invalid credentials",
    lambda: storage_failure("rest-auth", "invalid-credentials")
)

test(
    "A05-05", "Missing bucket",
    lambda: storage_failure("rest-bucket", "missing-bucket")
)

test("A05-06", "No false completed", no_false_completed)
test("A05-07", "Idempotency", idempotency)
test("A05-08", "Job isolation", isolation)
test("A05-09", "Engine unavailable", engine_failure)
test("A05-10", "Data integrity", integrity)
test("A05-11", "REST contract", rest_contract)

passed = sum(r["result"] == "PASS" for r in RESULTS)

save("RESULT.json", {
    "stage": "S3-V1-A05",
    "passed": passed,
    "total": 11,
    "fixture_mode": True,
    "real_rest": True,
    "real_minio": True,
    "gpu_used": False,
    "results": RESULTS
})

print(f"REGRESSION: {passed}/11", flush=True)

raise SystemExit(0 if passed == 11 else 1)
