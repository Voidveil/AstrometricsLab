from threading import Event
from time import monotonic, sleep

import catalog_sync


def wait_for_sync(manager):
    limit=monotonic()+5
    while manager.read()[0] and monotonic()<limit:
        sleep(.02)
    assert not manager.read()[0]


def test_sync_startup_and_partial_failure(tmp_path,monkeypatch):
    path=tmp_path/"settings.json"
    gate=Event()
    calls=[]
    def fake(table):
        calls.append(table)
        gate.wait(timeout=3)
        return table!="toi"
    monkeypatch.setattr(catalog_sync.refresh,"refresh",fake)
    manager=catalog_sync.SyncManager(path)
    assert not manager.automatic and not calls
    assert not manager.start([])
    assert manager.start(["toi","NGC","NGC"])
    assert not manager.start(["JPL"])
    gate.set()
    wait_for_sync(manager)
    assert sorted(calls)==["NGC","toi"]
    assert manager.read()[1]["toi"]["state"].startswith("Failed")
    assert manager.read()[1]["NGC"]["state"]=="Synced"
    manager.set_startup(True)
    calls.clear()
    restarted=catalog_sync.SyncManager(path)
    wait_for_sync(restarted)
    assert sorted(calls)==sorted(catalog_sync.SOURCES)
    restarted.set_startup(False)
    calls.clear()
    assert not catalog_sync.SyncManager(path).automatic
    assert calls==[]


def test_stored_counts():
    for table in catalog_sync.SOURCES:
        assert catalog_sync.count_rows(table)>4000
