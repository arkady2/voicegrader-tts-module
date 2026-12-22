import json
import sys
import uuid
from pathlib import Path

out = Path(sys.argv[1])

def node(name, kind, version, position, parameters):
    return {
        "id": str(uuid.uuid4()),
        "name": name,
        "type": "n8n-nodes-base." + kind,
        "typeVersion": version,
        "position": position,
        "parameters": parameters
    }

def make(workflow_id, base_url, request_id):
    nodes = [
        node(
            "Start", "manualTrigger", 1,
            [0, 0], {}
        ),
        node(
            "Configuration", "code", 2,
            [220, 0], {
                "jsCode": (
                    "return [{json: "
                    + json.dumps({
                        "base_url": base_url,
                        "request": {
                            "request_id": request_id,
                            "language": "pl",
                            "audio_format": "wav",
                            "archive_format": "zip",
                            "items": [{
                                "item_id": "item-001",
                                "engine": "piper",
                                "voice_id": "pl_PL-gosia-medium",
                                "text": "Test integracji n8n i MinIO."
                            }]
                        }
                    })
                    + "}];"
                )
            }
        ),
        node(
            "Submit", "httpRequest", 4.2,
            [440, 0], {
                "method": "POST",
                "url": "={{ $json.base_url + '/v1/jobs' }}",
                "sendBody": True,
                "specifyBody": "json",
                "jsonBody": "={{ JSON.stringify($json.request) }}",
                "options": {
                    "timeout": 30000
                }
            }
        ),
        node(
            "Poll status", "httpRequest", 4.2,
            [660, 0], {
                "url": (
                    "={{ $('Configuration').first().json.base_url"
                    " + '/v1/jobs/'"
                    " + $('Submit').first().json.job_id }}"
                ),
                "options": {
                    "timeout": 30000
                }
            }
        ),
        node(
            "Check status", "code", 2,
            [880, 0], {
                "jsCode": """
const status = $input.first().json;
const terminal = [
  'completed',
  'completed_with_failures',
  'failed'
].includes(status.status);

if (!terminal && $runIndex >= 180) {
  throw new Error('TTS job polling timeout');
}

return [{
  json: {
    ...status,
    terminal,
    poll_attempt: $runIndex + 1
  }
}];
"""
            }
        ),
        node(
            "Terminal?", "if", 2.2,
            [1100, 0], {
                "conditions": {
                    "options": {
                        "caseSensitive": True,
                        "leftValue": "",
                        "typeValidation": "strict",
                        "version": 2
                    },
                    "conditions": [{
                        "id": str(uuid.uuid4()),
                        "leftValue": "={{ $json.terminal }}",
                        "rightValue": "",
                        "operator": {
                            "type": "boolean",
                            "operation": "true",
                            "singleValue": True
                        }
                    }],
                    "combinator": "and"
                },
                "options": {}
            }
        ),
        node(
            "Poll delay", "code", 2,
            [1100, 220], {
                "jsCode": """
await new Promise(resolve => setTimeout(resolve, 1000));
return $input.all();
"""
            }
        ),
        node(
            "Result", "code", 2,
            [1320, -100], {
                "jsCode": """
const result = $input.first().json;
if (result.status !== 'completed') {
  throw new Error(
    'TTS_JOB_FAILED:' + JSON.stringify(result)
  );
}
if (!result.archive_url || !result.sha256) {
  throw new Error('Missing completed archive metadata');
}
return [{json: result}];
"""
            }
        ),
        node(
            "Download archive", "httpRequest", 4.2,
            [1540, -100], {
                "url": (
                    "={{ $('Configuration').first().json.base_url"
                    " + '/v1/results/' + $json.job_id + '/archive' }}"
                ),
                "options": {
                    "timeout": 30000,
                    "response": {
                        "response": {
                            "responseFormat": "file",
                            "outputPropertyName": "archive"
                        }
                    }
                }
            }
        ),
        node(
            "Verify binary", "code", 2,
            [1760, -100], {
                "jsCode": """
const item = $input.first();
const buffer = await this.helpers.getBinaryDataBuffer(
  0, 'archive'
);
const status = $('Result').first().json;

if (buffer.length !== status.byte_size) {
  throw new Error('Archive byte size mismatch');
}

return [{
  json: {
    ...status,
    archive_base64: buffer.toString('base64'),
    n8n_archive_bytes: buffer.length
  }
}];
"""
            }
        )
    ]

    def edge(target):
        return {
            "node": target,
            "type": "main",
            "index": 0
        }

    connections = {}

    for source, target in [
        ("Start", "Configuration"),
        ("Configuration", "Submit"),
        ("Submit", "Poll status"),
        ("Poll status", "Check status"),
        ("Check status", "Terminal?"),
        ("Poll delay", "Poll status"),
        ("Result", "Download archive"),
        ("Download archive", "Verify binary")
    ]:
        connections[source] = {
            "main": [[edge(target)]]
        }

    connections["Terminal?"] = {
        "main": [
            [edge("Result")],
            [edge("Poll delay")]
        ]
    }

    return {
        "id": workflow_id,
        "name": "TTSCompare REST S3 " + workflow_id,
        "active": False,
        "nodes": nodes,
        "connections": connections,
        "settings": {
            "executionOrder": "v1"
        },
        "pinData": {}
    }

cases = [
    ("a06off", "http://rest-off:8000", "a06-off"),
    ("a06on", "http://rest-on:8000", "a06-on"),
    ("a06replay", "http://rest-on:8000", "a06-on"),
    ("a06isolation", "http://rest-on:8000", "a06-isolation"),
    ("a06failure", "http://rest-failure:8000", "a06-failure")
]

for workflow_id, url, request_id in cases:
    workflow = make(workflow_id, url, request_id)

    (out / f"{workflow_id}.json").write_text(
        json.dumps(workflow, indent=2)
    )

    print("GENERATED:", workflow_id)

portable = make(
    "ttscompareRestS3",
    "http://ttscompare-rest:8000",
    "ttscompare-request-001"
)

(out / "workflow-rest-s3.json").write_text(
    json.dumps(portable, indent=2)
)

print("PASS: portable workflow candidate generated")
