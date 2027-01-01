"""One background sync per running lab, shared by its browser tabs."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import csv
import gzip
import json
import os
from pathlib import Path
from threading import Lock, Thread

import refresh

SOURCES = {
    "pscomppars":"NASA · Confirmed planets",
    "toi":"NASA · TESS detections",
    "cumulative":"NASA · Kepler detections",
    "NGC":"OpenNGC · Deep sky",
    "JPL":"JPL · Small bodies",
}
SETTINGS = Path(os.getenv("LOCALAPPDATA") or Path.home()/".local"/"share")/"AstrometricsLab"/"sync.json"


def snapshot(table):
    return refresh.small_bodies.TARGET if table=="JPL" else refresh.ROOT/(table+".csv.gz")


def count_rows(table):
    with gzip.open(snapshot(table),"rt",encoding="utf-8-sig") as stream:
        if table=="JPL":
            return len(json.load(stream)["data"])
        return sum(1 for row in csv.reader(stream,delimiter=";" if table=="NGC" else ","))-1


class SyncManager:
    def __init__(self, path=SETTINGS):
        self.path=path
        self.lock=Lock()
        self.busy=False
        self.status={}
        self.last_run=[]
        try:
            saved=json.loads(path.read_text(encoding="utf8"))
            self.automatic=saved.get("startup") is True
            self.status={k:v for k,v in saved.get("status",{}).items() if k in SOURCES}
        except (OSError,ValueError,AttributeError):
            self.automatic=False
        if self.automatic:
            self.start(SOURCES)

    def _save(self):
        self.path.parent.mkdir(exist_ok=True,parents=True)
        temp=self.path.with_suffix(".tmp")
        state={"startup":self.automatic,"status":{k:v for k,v in self.status.items()
                if v["state"] not in ("Queued","Checking")}}
        temp.write_text(json.dumps(state),encoding="utf8")
        temp.replace(self.path)

    def set_startup(self, enabled):
        with self.lock:
            previous=self.automatic
            self.automatic=enabled
            try:
                self._save()
            except OSError:
                self.automatic=previous
                raise

    def read(self):
        with self.lock:
            return self.busy, self.status.copy(), self.last_run.copy()

    def start(self,tables):
        requested=list(dict.fromkeys(t for t in tables if t in SOURCES))
        with self.lock:
            if self.busy or not requested:
                return False
            self.busy=True
            self.last_run=requested
            for table in requested:
                self.status[table]={"state":"Queued"}
        Thread(target=self._run,args=(requested,),daemon=True).start()
        return True

    def _check(self,table):
        with self.lock:
            self.status[table]={"state":"Checking"}
        state="Failed · saved data kept"
        try:
            if refresh.refresh(table):
                state="Synced"
        except Exception as exc:
            print("Sync error",table,exc)
        with self.lock:
            self.status[table]={"state":state,"time":datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}

    def _run(self,requested):
        try:
            with ThreadPoolExecutor(max_workers=3) as pool:
                list(pool.map(self._check,requested))
        finally:
            with self.lock:
                self.busy=False
                try:
                    self._save()
                except OSError as exc:
                    print("Could not save sync status",exc)
