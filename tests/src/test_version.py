from codeforces.src.utils.version import VersionInfo, get_version_info


def test_version_info_uses_environment(monkeypatch):
    monkeypatch.setenv("APP_REVISION", "abc1234")
    monkeypatch.setenv("APP_REVISION_DATE", "2026-11-30")

    assert get_version_info() == VersionInfo(
        revision="abc1234",
        commit_date="2026-11-30",
    )


def test_version_info_falls_back_to_git(monkeypatch):
    monkeypatch.delenv("APP_REVISION", raising=False)
    monkeypatch.delenv("APP_REVISION_DATE", raising=False)
    monkeypatch.setattr(
        "codeforces.src.utils.version._read_git_version",
        lambda: ("def5678", "2026-11-29"),
    )

    assert get_version_info() == VersionInfo(
        revision="def5678",
        commit_date="2026-11-29",
    )
