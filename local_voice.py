"""Optional user-installed Piper service. Only the local app receives its session key."""
import atexit
import io
import json
import os
import re
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOME = Path(os.getenv("LOCALAPPDATA") or Path.home()/".local"/"share") / "AstrometricsLab" / "voice"
HOME = Path(os.getenv("ASTROMETRICS_VOICE_HOME",str(HOME)))
MANAGED = HOME / "fedcomp-v1"
EXECUTABLE = Path("engine") / ("Scripts/python.exe" if os.name=="nt" else "bin/python")
FILENAME = "en_US-fedcomp-medium.onnx"


def location():
    for root in (HOME, MANAGED):
        if root==MANAGED and not (root/"ready").is_file():
            continue
        if all((root/p).is_file() for p in (EXECUTABLE,FILENAME,FILENAME+".json")):
            return root
    return None


_lock = threading.Lock()
_process = None
_endpoint = None


def start():
    global _process, _endpoint
    with _lock:
        if _process is not None and _process.poll() is None:
            return _endpoint
        return _launch()


def _launch():
    global _process, _endpoint
    root = location()
    if not root:
        return None
    proc = subprocess.Popen([str(root/EXECUTABLE),str(Path(__file__).resolve())],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    line = proc.stdout.readline()
    if not line:
        return None
    atexit.register(proc.terminate)
    _process, _endpoint = proc, json.loads(line)
    return _endpoint


def pronounce(text):
    """Piper pronunciation hints leave the displayed report untouched."""
    text = re.sub(r"\bSol\b","Sole",text)
    text = re.sub(r"\bAntares\b","Ant-air-eez",text,flags=re.IGNORECASE)
    text = text.replace("G two V", "gee two vee")
    return re.sub(r"(?<![0-9,])5,778 kelvin","five thousand, seven hundred seventy eight kelvin",text)


def master_report(raw):
    """Preview A's low-cut, presence boost and soft peak control."""
    import numpy as np
    try:
        from scipy.signal import butter, sosfilt, lfilter, iirpeak
    except ImportError:
        return raw
    with wave.open(io.BytesIO(raw),"rb") as wav:
        rate=wav.getframerate()
        x=np.frombuffer(wav.readframes(wav.getnframes()),dtype="<i2").astype(float)/32768
    if not len(x) or not x.any():
        return raw
    x=sosfilt(butter(2,[81,min(8650,rate*.46)],fs=rate,btype="bandpass",output="sos"),x)
    x+=.10*lfilter(*iirpeak(2250,.9,fs=rate),x)
    x=np.tanh(1.55*x)
    x*=min(.115/np.sqrt(np.mean(x*x)),.91/np.max(abs(x)))
    dest=io.BytesIO()
    with wave.open(dest,"wb") as wav:
        wav.setparams((1,2,rate,0,"NONE","not compressed"))
        wav.writeframes((x*32767).astype("<i2").tobytes())
    return dest.getvalue()


def serve():
    from piper_tts import PiperVoice, SynthesisConfig

    token = secrets.token_urlsafe(32)
    engine = None
    speaking = threading.Lock()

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
                with speaking:
                    if engine is None:
                        engine = PiperVoice.load(str(location()/FILENAME))
                    buf = io.BytesIO()
                    with wave.open(buf,"wb") as wav:
                        engine.synthesize_wav(pronounce(text),wav,SynthesisConfig(length_scale=pace, noise_scale=.52, noise_w_scale=.44, sentence_silence=.13))
                    payload = master_report(buf.getvalue())
            except Exception:
                return self.respond(500)
            try:
                self.respond(200,payload)
            except (ConnectionAbortedError,ConnectionResetError,BrokenPipeError):
                pass

    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        print(json.dumps(dict(endpoint=f"http://127.0.0.1:{server.server_port}/speak",key=token)),flush=True)
        # Load the optional filter before the watchdog holds the stdin pipe.
        try:
            import scipy.signal
        except ImportError:
            pass
        def watch_parent():
            sys.stdin.buffer.read()
            server.shutdown()
        threading.Thread(target=watch_parent,daemon=True).start()
        server.serve_forever()


if __name__=="__main__":
    serve()
