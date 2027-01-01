import io

import pytest

import local_voice
import voice_install


def test_bad_download_never_installs(tmp_path,monkeypatch):
    monkeypatch.setattr(voice_install,"urlopen",lambda *args,**kwargs:io.BytesIO(b"not the model"))
    with pytest.raises(ValueError,match="verified"):
        voice_install.install(tmp_path,lambda *args:None)
    assert not list(tmp_path.iterdir())


def test_install_only_enables_verified_voice(tmp_path,monkeypatch):
    home=tmp_path/"voice"
    managed=home/"fedcomp-v1"
    monkeypatch.setattr(local_voice,"HOME",home)
    monkeypatch.setattr(local_voice,"MANAGED",managed)
    monkeypatch.setattr(voice_install,"fetch",lambda *args:None)
    def fake_unpack(archive,model):
        model.write_bytes(b"model")
        model.with_suffix(".onnx.json").write_text("{}")
    monkeypatch.setattr(voice_install,"unpack",fake_unpack)
    def fail_smoke(args,*a):
        if "-c" in args:
            raise RuntimeError("No audio")
    monkeypatch.setattr(voice_install,"run",fail_smoke)
    with pytest.raises(RuntimeError,match="No audio"):
        voice_install.install(managed,lambda *args:None)
    assert not (managed/"ready").exists()
    assert local_voice.location() is None
    python=managed/local_voice.EXECUTABLE
    python.parent.mkdir(parents=True)
    python.touch()
    monkeypatch.setattr(voice_install,"run",lambda *args:None)
    voice_install.install(managed,lambda *args:None)
    assert local_voice.location()==managed
    assert not voice_install.Installer().start()


def test_manual_install_preferred(tmp_path,monkeypatch):
    monkeypatch.setattr(local_voice,"HOME",tmp_path)
    monkeypatch.setattr(local_voice,"MANAGED",tmp_path/"managed")
    for name in [local_voice.EXECUTABLE,local_voice.FILENAME,local_voice.FILENAME+".json"]:
        file=tmp_path/name
        file.parent.mkdir(parents=True,exist_ok=True)
        file.touch()
    assert local_voice.location()==tmp_path
    assert not voice_install.Installer().start()

def test_sol_pronunciation():
    assert local_voice.pronounce("Antares.")=="Ant-air-eez."
    assert local_voice.pronounce("Sol, the Sun.")=="Sole, the Sun."
    assert local_voice.pronounce("Solar System")=="Solar System"
    assert "seven hundred" in local_voice.pronounce("5,778 kelvin")
    assert local_voice.pronounce("15,778 kelvin")=="15,778 kelvin"
