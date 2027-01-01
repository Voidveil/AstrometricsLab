import os
import json
import logging
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)
TELEMETRY_PATH = os.path.join(LOG_DIR, "astrometrics_telemetry.jsonl")


def get_astrometrics_logger(name="astrometrics", prefix="session"):
    """Creates a file + stream logger for the Astrometrics Lab."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = os.path.join(LOG_DIR, f"astrometrics_{prefix}_{ts}.log")
    logger = logging.getLogger(f"{name}_{ts}")
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    logger.handlers.clear()

    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)
    logger.addHandler(ch)
    return logger, log_path


def log_lab_telemetry(subsystem, message, payload=None, level="INFO"):
    """Writes a structured Astrometrics Lab telemetry event to JSONL."""
    rec = {
        "ts_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "level": level,
        "subsystem": subsystem,
        "message": message,
        "payload": payload or {},
    }
    try:
        with open(TELEMETRY_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, default=str) + "\n")
    except OSError:
        pass
    return rec


def list_lab_logs(limit=20):
    """Lists recent Astrometrics log files in logs/."""
    if not os.path.isdir(LOG_DIR):
        return []
    out = []
    for fname in os.listdir(LOG_DIR):
        fpath = os.path.join(LOG_DIR, fname)
        if os.path.isfile(fpath) and (fname.endswith(".log") or fname.endswith(".jsonl")):
            st_stat = os.stat(fpath)
            out.append({
                "File": fname,
                "Path": fpath,
                "Size_KB": round(st_stat.st_size / 1024.0, 2),
                "Modified": datetime.fromtimestamp(st_stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })
    out.sort(key=lambda x: x["Modified"], reverse=True)
    return out[:limit]


def read_log_tail(path, max_lines=150):
    """Reads trailing lines from a log file."""
    if not path or not os.path.isfile(path):
        return ""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    return "".join(lines[-max_lines:])
