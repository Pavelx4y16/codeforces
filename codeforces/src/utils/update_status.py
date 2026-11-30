from dataclasses import dataclass
from threading import Lock
from typing import Dict

from codeforces.src.utils.observer import ObserverI


@dataclass(frozen=True)
class ContestUpdateSnapshot:
    running: bool
    completed: bool
    progress: float
    message: str


class ContestUpdateStatus(ObserverI):
    def __init__(self):
        self._lock = Lock()
        self._running = False
        self._completed = False
        self._progress = 0
        self._message = ""

    def start(self) -> bool:
        with self._lock:
            if self._running:
                return False

            self._running = True
            self._completed = False
            self._progress = 0
            self._message = ""
            return True

    def update(self, value):
        with self._lock:
            self._progress = max(0, min(value * 100, 100))

    def finish(self, successful: int, total: int, errors: Dict[str, str]):
        failed = len(errors)
        lines = [
            "Contest update completed.",
            f"Successfully updated and saved: {successful} of {total}.",
            f"Failed: {failed}.",
        ]
        if errors:
            lines.extend(["", "Errors:"])
            errors_by_message = {}
            for nick_name, error in errors.items():
                errors_by_message.setdefault(error, []).append(nick_name)
            lines.extend(
                f"- {', '.join(nick_names)}: {error}"
                for error, nick_names in errors_by_message.items()
            )

        with self._lock:
            self._running = False
            self._completed = True
            self._progress = 100
            self._message = "\n".join(lines)

    def fail(self, error: str):
        with self._lock:
            self._running = False
            self._completed = True
            self._message = (
                "Contest update failed. Successful results could not be confirmed as saved.\n\n"
                f"Error: {error}"
            )

    def snapshot(self) -> ContestUpdateSnapshot:
        with self._lock:
            return ContestUpdateSnapshot(
                running=self._running,
                completed=self._completed,
                progress=self._progress,
                message=self._message,
            )
