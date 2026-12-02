"""A `RemoteFolder` reached with rclone (`rclone lsf`, `rclone copyto`), such as Google Drive.

Set the remote up once with `rclone config`; its tokens stay in rclone's own config file.
"""

import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

type Run = Callable[..., subprocess.CompletedProcess[str]]


class RcloneFolder:
    """The files directly in `remote`, such as `gdrive:Takeout`."""

    def __init__(self, remote: str, run: Run = subprocess.run) -> None:
        """Run rclone with `run` (subprocess.run; tests pass a fake)."""
        self.remote = remote
        self.run = run

    def names(self) -> list[str]:
        """The file names in the folder, sorted (sub-folders left out)."""
        out = self._rclone("lsf", "--files-only", self.remote)
        return sorted(line for line in out.splitlines() if line and not line.endswith("/"))

    def download(self, name: str, to: Path) -> None:
        """Copy the file `name` to `to`."""
        self._rclone("copyto", f"{self.remote.rstrip('/')}/{name}", str(to))

    def _rclone(self, *args: str) -> str:
        command = ["rclone", *args]
        try:
            done = self.run(command, capture_output=True, text=True, check=False)
        except FileNotFoundError as error:
            raise OSError(f"rclone is not installed ({error})") from None
        if done.returncode != 0:
            raise OSError(f"{' '.join(command)} failed: {_last_line(done.stderr)}")
        return done.stdout


def _last_line(text: Any) -> str:
    lines = str(text or "").strip().splitlines()
    return lines[-1] if lines else "no message"
