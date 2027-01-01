"""Optional user-installed Piper service. Only the local app receives its session key."""
import atexit
import io
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import wave
from http.server import BaseHTTPRequestHandler, HTTPServer

HOME = Path(os.getenv("LOCALAPPDATA") or Path.home()/".local"/"share") / "AstrometricsLab" / "voice"
PYTHON = HOME / "engine" / ("Scripts/python.exe" if os.name=="nt" else "bin/python")
MODEL = HOME / "en_US-fedcomp-medium.onnx"


def start():
    if not all(p.is_file() for p in (PYTHON, MODEL, Path(str(MODEL)+".json"))):
        return None
    proc = subprocess.Popen([str(PYTHON),str(Path(__file__).resolve())],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    line = proc.stdout.readline()
    if not line:
        return None
    atexit.register(proc.terminate)
    return json.loads(line)


def serve():
    from piper_tts import PiperVoice, SynthesisConfig

    token = secrets.token_urlsafe(32)
    engine = None

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def respond(self, status, body=b""):
            self.send_response(status)
            self.send_header("Access-Control-Allow-Origin","*")
            self.send_header("Access-Control-Allow-Methods","POST")
            self.send_header("Access-Control-Allow-Headers","X-Voice-Key, Content-Type")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Type","audio/wav")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            if body:
                self.wfile.write(body)

        def do_OPTIONS(self):
            self.respond(204)

        def do_POST(self):
            nonlocal engine
            if self.path!="/speak" or self.headers.get("X-Voice-Key") != token:
                return self.respond(403)
            try:
                size = int(self.headers.get("Content-Length","0"))
                if not 0<size<=4096:
                    return self.respond(413)
                data = json.loads(self.rfile.read(size))
                text = data["text"]
                if not isinstance(text,str) or not 0<len(text)<=450:
                    return self.respond(400)
                pace = max(.85,min(1.4,float(data["pace"])))
                if engine is None:
                    engine = PiperVoice.load(str(MODEL))
                buf = io.BytesIO()
                with wave.open(buf,"wb") as wav:
                    engine.synthesize_wav(text,wav,SynthesisConfig(length_scale=pace,sentence_silence=.23))
                payload = buf.getvalue()
            except Exception:
                return self.respond(500)
            try:
                self.respond(200,payload)
            except (ConnectionAbortedError,ConnectionResetError,BrokenPipeError):
                pass

    with HTTPServer(("127.0.0.1",0),Handler) as server:
        print(json.dumps(dict(endpoint=f"http://127.0.0.1:{server.server_port}/speak",key=token)),flush=True)
        def watch_parent():
            sys.stdin.buffer.read()
            server.shutdown()
        threading.Thread(target=watch_parent,daemon=True).start()
        server.serve_forever()


if __name__=="__main__":
    serve()
