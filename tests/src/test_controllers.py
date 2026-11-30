from codeforces.src.codeforces_api.api import ContestUpdateResult
from codeforces.src.controllers import controllers
from codeforces.src.utils.update_status import ContestUpdateStatus


def test_background_update_reports_successes_and_failures(monkeypatch):
    status = ContestUpdateStatus()
    status.start()
    result = ContestUpdateResult(
        contests={"successful": []},
        errors={"failed": "Timeout: proxy timed out"},
        total=2,
    )
    monkeypatch.setattr(controllers, "contest_update_status", status)
    monkeypatch.setattr(controllers, "update_contests", lambda _tab_name: result)

    controllers.run_contests_update("гомель")

    snapshot = status.snapshot()
    assert snapshot.completed is True
    assert "Successfully updated and saved: 1 of 2." in snapshot.message
    assert "failed: Timeout: proxy timed out" in snapshot.message


def test_background_update_reports_fatal_error(monkeypatch):
    status = ContestUpdateStatus()
    status.start()
    monkeypatch.setattr(controllers, "contest_update_status", status)

    def fail_update(_tab_name):
        raise OSError("disk is full")

    monkeypatch.setattr(controllers, "update_contests", fail_update)

    controllers.run_contests_update("гомель")

    snapshot = status.snapshot()
    assert snapshot.completed is True
    assert "OSError: disk is full" in snapshot.message
