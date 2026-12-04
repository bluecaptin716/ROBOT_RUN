import json
from pathlib import Path

DEFAULT_PATH = Path.home() / ".robot_run" / "record.json"


def score_or_zero(value):
    if type(value) is int and value >= 0:
        return value
    return 0


def _read_records(path):
    try:
        contents = path.read_text(encoding="utf-8")
        record = json.loads(contents)
    except (FileNotFoundError, ValueError):
        return 0, 0
    if not isinstance(record, dict):
        return 0, 0
    best_stage = score_or_zero(record.get("best_stage"))
    best_kills = score_or_zero(record.get("best_kills"))
    return best_stage, best_kills


def load_records(path):
    try:
        return _read_records(path)
    except OSError:
        return 0, 0


def save_records(path, stage_number, kills):
    import fcntl

    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(".lock")
    with lock_path.open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        saved_stage, saved_kills = _read_records(path)
        best_stage = max(saved_stage, score_or_zero(stage_number))
        best_kills = max(saved_kills, score_or_zero(kills))
        if best_stage == saved_stage and best_kills == saved_kills:
            return best_stage, best_kills

        temporary_path = path.with_suffix(".tmp")
        new_record = {"best_stage": best_stage, "best_kills": best_kills}
        contents = json.dumps(new_record)
        temporary_path.write_text(contents + "\n", encoding="utf-8")
        temporary_path.replace(path)
        return best_stage, best_kills


def load_best(path):
    best_stage, _ = load_records(path)
    return best_stage


def save_best(path, stage_number):
    best_stage, _ = save_records(path, stage_number, 0)
    return best_stage
