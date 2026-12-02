"""History importer `drive`: a Google Takeout export still in Google Drive, one part at a time.

Takeout can save its archive parts to Drive. A Nest export is often hundreds of GB, so each
part is downloaded into the Private Data Store, its clips of the chosen `cameras` are read,
and the part is deleted before the next one. Finished parts are listed in `done.txt`, so a
run that stops can be started again.
"""

from collections.abc import Collection, Iterator, Mapping
from pathlib import Path
from typing import Any

from catpoop.config import Config, ConfigError
from catpoop.history.importer import HistoryClip
from catpoop.history.rclone_folder import RcloneFolder
from catpoop.history.takeout import camera_clips, cameras_option
from catpoop.interfaces import RemoteFolder
from catpoop.registry import DEFAULT, HISTORY_IMPORTER

_ARCHIVES = (".zip", ".tgz", ".tar.gz", ".tar")


class DriveImporter:
    """Reads the Takeout parts in `folder`, downloading each into `downloads` in turn."""

    def __init__(
        self, folder: RemoteFolder, downloads: Path, cameras: Collection[str] = ()
    ) -> None:
        """Keep clips under a camera folder named in `cameras` (all clips if empty)."""
        self.folder = folder
        self.downloads = downloads
        self.cameras = frozenset(cameras)

    def clips(self) -> Iterator[HistoryClip]:
        """Every wanted clip in every part not done yet."""
        self.downloads.mkdir(parents=True, exist_ok=True)
        done_file = self.downloads / "done.txt"
        done = set(done_file.read_text().split()) if done_file.exists() else set()
        for name in self.folder.names():
            if name in done or not name.lower().endswith(_ARCHIVES):
                continue
            part = self.downloads / name
            partial = self.downloads / f"{name}.part"
            self.folder.download(name, partial)
            partial.replace(part)
            yield from camera_clips(part, "drive", self.cameras)
            part.unlink()
            with done_file.open("a") as file:
                file.write(f"{name}\n")


@DEFAULT.part(HISTORY_IMPORTER, "drive")
def _create(config: Config, options: Mapping[str, Any]) -> DriveImporter:
    remote = options.get("remote")
    if not isinstance(remote, str) or not remote:
        raise ConfigError('history drive: set remote, e.g. remote = "gdrive:Takeout"')
    downloads = config.paths.private_data_store / "history" / "downloads" / "drive"
    return DriveImporter(RcloneFolder(remote), downloads, cameras_option("drive", options))
