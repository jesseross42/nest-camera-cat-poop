import subprocess
from pathlib import Path

import pytest

from catpoop.history.rclone_folder import RcloneFolder


class FakeRun:
    def __init__(self, stdout: str = "", returncode: int = 0) -> None:
        self.stdout = stdout
        self.returncode = returncode
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str], **kwargs) -> subprocess.CompletedProcess[str]:
        self.calls.append(args)
        return subprocess.CompletedProcess(args, self.returncode, self.stdout, "rclone: broke")


def test_lists_the_files_in_the_remote_folder():
    run = FakeRun("takeout-1-002.tgz\ntakeout-1-001.tgz\nsub/\n")
    assert RcloneFolder("gdrive:Takeout", run).names() == ["takeout-1-001.tgz", "takeout-1-002.tgz"]
    assert run.calls == [["rclone", "lsf", "--files-only", "gdrive:Takeout"]]


def test_downloads_one_file(tmp_path: Path):
    run = FakeRun()
    RcloneFolder("gdrive:Takeout/", run).download("a.tgz", tmp_path / "a.tgz")
    assert run.calls == [["rclone", "copyto", "gdrive:Takeout/a.tgz", str(tmp_path / "a.tgz")]]


def test_rclone_failing_is_an_os_error():
    with pytest.raises(OSError, match="broke"):
        RcloneFolder("gdrive:Takeout", FakeRun(returncode=1)).names()


def test_rclone_missing_is_an_os_error():
    def missing(args, **kwargs):
        raise FileNotFoundError("rclone")

    with pytest.raises(OSError, match="rclone"):
        RcloneFolder("gdrive:Takeout", missing).names()
