"""Opt-in installation of the verified Fedcomp release in a private environment."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
from urllib.request import urlopen

import local_voice

URL = ("https://www.dropbox.com/scl/fi/41pvyoo9lvpie2kabky4x/fedcomp.7z"
       "?rlkey=85twwxj7rrq34c1u5x5ew585r&st=hfvjg42o&dl=1")
SIZE = 114209207
SHA256 = "1d20b36501e4b3a450f238fb4e6f62c4a07bb4c39497798450425c2e80d494f4"
MODEL_SIZE = 114204023
MODEL_HASH = "24a3594752263e7489253052e39a0308aaa1a514ae0c27b4325cb6a5a982338c"


def fetch(path, progress):
    digest = hashlib.sha256()
    total = 0
    with urlopen(URL, timeout=90) as response, path.open("wb") as file:
        while chunk := response.read(1024*1024):
            total += len(chunk)
            if total > SIZE:
                raise ValueError("Unexpected download size. No model was installed.")
            digest.update(chunk)
            file.write(chunk)
            progress(int(40*total/SIZE), f"Downloading voice · {total//1000000} of 114 MB")
    if total != SIZE or digest.hexdigest() != SHA256:
        raise ValueError("Download did not match the verified Fedcomp release. No model was installed.")


def unpack(archive, model):
    # This pinned 7z uses the Copy method. Read only its two known byte ranges.
    # No external unpacker, archive paths, or executable files are used.
    with archive.open("rb") as file:
        file.seek(32)
        data = file.read(MODEL_SIZE)
        if hashlib.sha256(data).hexdigest() != MODEL_HASH:
            raise ValueError("Unexpected Fedcomp model contents.")
        config = json.loads(file.read(4985))
    config["dataset"] = model.stem
    config["inference"]["length_scale"] = 1.1
    model.write_bytes(data)
    model.with_suffix(".onnx.json").write_text(json.dumps(config,indent=2),encoding="utf8")


def run(args, timeout=600):
    result = subprocess.run(args, capture_output=True, timeout=timeout,
                            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if result.returncode:
        print("Voice setup:",result.stderr.decode(errors="replace")[-1000:])
        raise RuntimeError("Voice setup failed. Check internet access, disk space and Python compatibility.")


def install(home, progress):
    home.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=home) as folder:
        stage = Path(folder)
        archive = stage/"voice.7z"
        fetch(archive,progress)
        model = stage/local_voice.FILENAME
        unpack(archive,model)
        progress(45,"Creating a separate Python environment")
        run([sys.executable,"-m","venv",str(home/"engine")])
        python = str(home/local_voice.EXECUTABLE)
        progress(55,"Installing Piper and audio filters")
        run([python,"-m","pip","install","--disable-pip-version-check","--only-binary=:all:",
             "piper-tts==1.9.3","scipy>=1.15.3,<2"])
        progress(93,"Testing local speech")
        run([python,"-c",
             "import io,sys,wave,scipy.signal\n"
             "from piper_tts import PiperVoice\n"
             "buf=io.BytesIO()\n"
             "with wave.open(buf,'wb') as f: PiperVoice.load(sys.argv[1]).synthesize_wav('Sol.',f)\n"
             "if len(buf.getvalue())<1024: raise ValueError('No audio')",str(model)],120)
        # Publish the readiness marker only after both files and the engine work.
        for path in (model,model.with_suffix(".onnx.json")):
            path.replace(home/path.name)
        (home/"ready").write_text(SHA256,encoding="ascii")


class Installer:
    def __init__(self):
        self.lock = threading.Lock()
        self.state = ("idle",0,"")

    def read(self):
        with self.lock:
            return self.state

    def start(self):
        with self.lock:
            if self.state[0]=="running" or local_voice.location():
                return False
            self.state=("running",0,"Connecting to the model source")
        threading.Thread(target=self._worker,daemon=True).start()
        return True

    def _progress(self,percent,message):
        with self.lock:
            self.state=("running",percent,message)

    def _worker(self):
        try:
            install(local_voice.MANAGED,self._progress)
            state=("done",100,"Fedcomp is ready.")
        except Exception as exc:
            state=("failed",0,str(exc))
        with self.lock:
            self.state=state
