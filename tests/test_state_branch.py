import os
import subprocess
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"

GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
}


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=repo, env=GIT_ENV, check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    (repo / "README").write_text("code\n", encoding="utf-8")
    _git(repo, "add", "README")
    _git(repo, "commit", "-m", "init")
    return repo


def _run(repo: Path, script: str, db_path: Path) -> str:
    result = subprocess.run(
        ["bash", str(SCRIPTS / script)],
        cwd=repo,
        env={**GIT_ENV, "DB_PATH": str(db_path), "STATE_BRANCH": "state"},
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def test_state_branch_roundtrip_keeps_only_the_database(tmp_path):
    repo = _repo(tmp_path)
    db_path = repo / "data" / "housetracker.db"
    db_path.parent.mkdir()
    original = b"sqlite-bytes-\x00\xff"
    db_path.write_bytes(original)

    assert _run(repo, "restore_state.sh", db_path) == "no state yet"
    assert _run(repo, "save_state.sh", db_path) == "updated"
    assert _git(repo, "ls-tree", "-r", "--name-only", "state") == "data/housetracker.db"

    db_path.unlink()
    assert _run(repo, "restore_state.sh", db_path) == "restored"
    assert db_path.read_bytes() == original

    assert _run(repo, "save_state.sh", db_path) == "unchanged"
    first = _git(repo, "rev-parse", "state")

    db_path.write_bytes(original + b"-2")
    assert _run(repo, "save_state.sh", db_path) == "updated"
    assert _git(repo, "rev-parse", "state") != first
    db_path.unlink()
    assert _run(repo, "restore_state.sh", db_path) == "restored"
    assert db_path.read_bytes() == original + b"-2"
