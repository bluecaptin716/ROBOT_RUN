import json
import os
from pathlib import Path


def load_best(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))["best_stage"]
        if type(value) is int and value >= 0:
            return value
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return 0


def save_best(path, stage_number):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        best = load_best(path)
        if stage_number > best:
            temp = path.with_suffix(".tmp")
            temp.write_text(json.dumps({"best_stage": stage_number}) + "\n", encoding="utf-8")
            temp.replace(path)
            best = stage_number
    return best


DEFAULT_PATH = Path.home() / ".robot_run" / "record.json"
