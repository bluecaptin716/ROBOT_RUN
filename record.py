import json
from pathlib import Path

DEFAULT_PATH = Path.home() / ".robot_run" / "record.json"


def load_best(path):
    try:
        contents = path.read_text(encoding="utf-8")
        record = json.loads(contents)
        best_stage = record["best_stage"]
    except (OSError, ValueError, KeyError, TypeError):
        return 0
    if type(best_stage) is int and best_stage >= 0:
        return best_stage
    return 0


def save_best(path, stage_number):
    import fcntl

    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(".lock")
    with lock_path.open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        best = load_best(path)
        if stage_number <= best:
            return best

        temporary_path = path.with_suffix(".tmp")
        new_record = {"best_stage": stage_number}
        contents = json.dumps(new_record)
        temporary_path.write_text(contents + "\n", encoding="utf-8")
        temporary_path.replace(path)
        return stage_number
