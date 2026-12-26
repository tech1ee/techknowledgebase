"""Run an owned CPU-only llama.cpp server with a tiny public test model.

Requires llama-server on PATH. Downloads a 1.2 MB ggml-org fixture into a
TemporaryDirectory, checks its SHA-256, binds loopback, and stops only its child.
This is runtime/protocol validation, not a useful assistant or performance test.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
from urllib.request import Request, build_opener, ProxyHandler
from urllib.error import HTTPError, URLError
import uuid

URL = "https://huggingface.co/ggml-org/models/resolve/main/tinyllamas/stories260K.gguf?download=true"
SHA256 = "270cba1bd5109f42d03350f60406024560464db173c0e387d91f0426d3bd256d"
SIZE = 1_185_376


def main():
    binary = shutil.which("llama-server")
    if not binary:
        raise SystemExit("Install llama.cpp with llama-server before running this lab.")
    # Explicitly bypass proxy environment settings for requests to our own loopback server.
    local_http = build_opener(ProxyHandler({}))
    public_http = build_opener()
    with tempfile.TemporaryDirectory(prefix="tech-local-llm-") as folder:
        folder = Path(folder)
        with public_http.open(Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
            raw = r.read(SIZE + 1)
        if len(raw) != SIZE or hashlib.sha256(raw).hexdigest() != SHA256:
            raise RuntimeError("Model fixture differs from the reviewed artifact; do not load it.")
        model = folder / "stories260K.gguf"
        model.write_bytes(raw)
        key = uuid.uuid4().hex
        alias = "tech-learning-" + uuid.uuid4().hex
        key_file = folder / "api-key.txt"
        key_file.write_text(key)
        key_file.chmod(0o600)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        command = [binary, "--model", str(model), "--alias", alias,
                   "--host", "127.0.0.1", "--port", str(port),
                   "--ctx-size", "512", "--parallel", "1", "--threads", "1",
                   "--threads-batch", "1", "--device", "none", "--n-gpu-layers", "0",
                   "--no-webui", "--no-slots", "--offline", "--api-key-file", str(key_file)]
        env = {k: v for k, v in os.environ.items() if not k.startswith("LLAMA_")}
        log_path = folder / "server.log"
        with log_path.open("w") as log:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env=env)
            try:
                def call(path, payload=None, authenticated=True):
                    headers = {"Content-Type": "application/json"}
                    if authenticated:
                        headers["Authorization"] = "Bearer " + key
                    body = None if payload is None else json.dumps(payload).encode()
                    with local_http.open(Request(base + path, data=body, headers=headers), timeout=10) as r:
                        return json.load(r)

                deadline = time.monotonic() + 30
                while True:
                    if process.poll() is not None:
                        raise RuntimeError("Owned server exited before readiness; inspect installed flags.")
                    try:
                        models = call("/v1/models")
                        if any(m["id"] == alias for m in models["data"]):
                            break
                        raise RuntimeError("Unexpected server identity on selected port")
                    except (URLError, TimeoutError):
                        if time.monotonic() >= deadline:
                            raise RuntimeError("Owned server readiness deadline exceeded")
                        time.sleep(.1)
                assert call("/health")["status"] == "ok"
                try:
                    call("/completion", {"prompt": "Hello", "n_predict": 1, "stream": False}, authenticated=False)
                except HTTPError as error:
                    assert error.code == 401
                else:
                    raise AssertionError("API unexpectedly accepted an unauthenticated request")
                result = call("/completion", {"prompt": "Once upon a time", "n_predict": 16,
                                               "temperature": 0, "seed": 19, "stream": False})
                assert isinstance(result["content"], str) and result["content"]
                assert 0 < result["tokens_predicted"] <= 16
                assert result["stop"] is True
                print(json.dumps({"model_sha256": SHA256, "model_bytes": SIZE,
                                  "server_identity": "verified unique alias", "health": "ok",
                                  "unauthenticated_request": "rejected with 401",
                                  "tokens_predicted": result["tokens_predicted"],
                                  "completion": result["content"],
                                  "scope": "CPU runtime smoke check only"}, indent=2))
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)


if __name__ == "__main__":
    main()
