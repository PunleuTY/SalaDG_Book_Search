import json
import os
from datetime import datetime, timezone
from pathlib import Path

from utils.config import REPORT_FILE, ROOT


def utc_now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def relative_path(path):
    path = Path(path)
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return os.path.relpath(path, ROOT).replace("\\", "/")


def load_report(report_file=REPORT_FILE):
    path = Path(report_file)
    if not path.exists():
        return {}

    try:
        with path.open("r", encoding="utf-8") as f:
            report = json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}

    return report if isinstance(report, dict) else {}


def append_report(section, payload, report_file=REPORT_FILE):
    path = Path(report_file)
    report = load_report(path)

    entries = report.get(section)
    if not isinstance(entries, list):
        entries = []

    entry = {"date": utc_now_iso(), **payload}
    entries.append(entry)
    report[section] = entries

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(path.name + ".tmp")
    with temporary_path.open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    os.replace(temporary_path, path)

    return entry
