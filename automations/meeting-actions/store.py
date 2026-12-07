"""Queue storage with a file lock (the cron run and queue_cli both write it)."""

import fcntl
import json
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "state"
QUEUE = STATE / "queue.json"


def load() -> list[dict]:
    return json.loads(QUEUE.read_text()) if QUEUE.exists() else []


def _save(q: list[dict]) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    tmp = QUEUE.with_suffix(".tmp")
    tmp.write_text(json.dumps(q, indent=2, ensure_ascii=False))
    tmp.replace(QUEUE)


@contextmanager
def locked_queue():
    """Read-modify-write the queue under an exclusive lock. Saves on clean exit."""
    STATE.mkdir(parents=True, exist_ok=True)
    with open(STATE / "queue.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            q = load()
            yield q
            _save(q)
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)
