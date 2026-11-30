from codeforces.src.utils.update_status import ContestUpdateStatus


def test_finished_status_reports_counts_and_error_details():
    status = ContestUpdateStatus()

    assert status.start() is True
    status.update(0.5)
    assert status.snapshot().progress == 50

    status.finish(
        successful=1,
        total=2,
        errors={"failed-user": "Timeout: proxy timed out"},
    )

    snapshot = status.snapshot()
    assert snapshot.completed is True
    assert snapshot.running is False
    assert "Successfully updated and saved: 1 of 2." in snapshot.message
    assert "failed-user: Timeout: proxy timed out" in snapshot.message


def test_failed_status_reports_fatal_error():
    status = ContestUpdateStatus()

    status.start()
    status.fail("OSError: disk is full")

    snapshot = status.snapshot()
    assert snapshot.completed is True
    assert "could not be confirmed as saved" in snapshot.message
    assert "OSError: disk is full" in snapshot.message


def test_finished_status_groups_identical_errors():
    status = ContestUpdateStatus()

    status.start()
    status.finish(
        successful=0,
        total=2,
        errors={
            "first-user": "CodeForcesApiError: HTTP 403: Forbidden",
            "second-user": "CodeForcesApiError: HTTP 403: Forbidden",
        },
    )

    message = status.snapshot().message
    assert "first-user, second-user: CodeForcesApiError: HTTP 403: Forbidden" in message
    assert message.count("CodeForcesApiError: HTTP 403: Forbidden") == 1
