import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import catalog


@pytest.fixture(scope="module")
def index():
    return catalog.records()


def test_systems(index):
    assert {r["name"] for r in index if r["host"] == "TRAPPIST-1"} == {
        "TRAPPIST-1 " + letter for letter in "bcdefgh"
    }
    assert len([r for r in index if r["host"] == "Sol (Sun)"]) == 10
    planet = next(r for r in index if r["name"] == "TRAPPIST-1 b")
    assert planet["fields"]["Detection"] == "Transit"
    assert planet["kind"] == "Confirmed exoplanet"


def test_eridani_system(index):
    hosts = [r for r in index if r["name"] in {"eps Eri", "Epsilon Eridani"}]
    assert len(hosts) == 1
    assert "eps Eri" in hosts[0]["aliases"].split("|")
    planet = next(r for r in index if r["name"] == "Epsilon Eridani b")
    assert planet["host"] == hosts[0]["name"] == "Epsilon Eridani"
    assert "eps Eri b" in planet["aliases"].split("|")


def test_archive_coverage(index):
    assert len([r for r in index if r["kind"] == "Confirmed exoplanet"]) == sum(
        1 for _ in catalog.rows("pscomppars")
    )
    assert any("M31" in r["aliases"].split("|") and r["name"] == "NGC 224" for r in index)
    assert any(r["group"] == "Compact" and r["name"] == "Sagittarius A*" for r in index)
    assert any(r["group"] == "Detections" and r["kind"] == "False positive" for r in index)
    stars = {r["name"] for r in index if r["group"] in {"Stars","Compact"}}
    assert not {r["host"] for r in index if r["host"]} - stars



def test_objects(index):
    objects = {r["fields"]["Designation"]:r for r in index if r["group"]=="Objects"}
    assert "Apophis" in objects["99942"]["name"]
    assert "2004 MN4" in objects["99942"]["aliases"]
    assert "Halley" in objects["1P"]["name"]
    assert "Bennu" in objects["101955"]["name"]


def test_bad_response_preserves_snapshot(tmp_path,monkeypatch):
    import io
    import refresh
    monkeypatch.setattr(refresh, "ROOT", tmp_path)
    target = tmp_path / "toi.csv.gz"
    target.write_bytes(b"old")
    monkeypatch.setattr(refresh.urllib.request,"urlopen",lambda *a,**kw:io.BytesIO(b"no,data"))
    assert not refresh.refresh("toi")
    assert target.read_bytes()==b"old"
    monkeypatch.setattr(refresh.small_bodies, "TARGET", target)
    monkeypatch.setattr(refresh.small_bodies, "urlopen",lambda *a,**kw:io.BytesIO(b"{}"))
    assert not refresh.refresh("JPL")
    assert target.read_bytes()==b"old"
