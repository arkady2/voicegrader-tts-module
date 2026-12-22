import hashlib
import json
import threading
import wave
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

root = Path("/evidence")

engines = {
    8005: ("omnivoice", None),
    18764: ("xtts", "Arek"),
    18767: ("chatterbox", "Arek"),
    18769: ("piper", "pl_PL-gosia-medium")
}

expected_text = (
    "To jest test wspólnych silników "
    "TTSCompare na serwerze TASK."
)

lock = threading.Lock()
servers = []

class Handler(BaseHTTPRequestHandler):

    def do_POST(self):
        engine, voice = engines[self.server.server_port]

        try:
            assert self.path == "/generate"

            size = int(self.headers["Content-Length"])
            assert 0 < size <= 10000

            request = json.loads(self.rfile.read(size))

            expected = {
                "text": expected_text,
                "language_id": "pl"
            }

            if voice is not None:
                expected["voice_id"] = voice

            assert request == expected, request

            path = root / f"{engine}.wav"
            audio = path.read_bytes()

            with wave.open(str(path), "rb") as wav:
                assert wav.getnframes() > 0
                assert wav.getframerate() > 0

            digest = hashlib.sha256(audio).hexdigest()

            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(audio)))
            self.end_headers()
            self.wfile.write(audio)

            with lock:
                print(json.dumps({
                    "engine": engine,
                    "request": request,
                    "bytes": len(audio),
                    "sha256": digest,
                    "fixture": True,
                    "status": "PASS"
                }), flush=True)

        except Exception as exc:
            print(json.dumps({
                "engine": engine,
                "status": "FAIL",
                "error": str(exc)
            }), flush=True)

            self.send_error(400, "Fixture contract mismatch")

    def log_message(self, fmt, *args):
        pass

for port in engines:
    server = ThreadingHTTPServer(
        ("127.0.0.1", port), Handler
    )

    servers.append(server)

    threading.Thread(
        target=server.serve_forever,
        daemon=True
    ).start()

print("ALL FOUR FIXTURES READY", flush=True)

threading.Event().wait()
