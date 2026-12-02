"""History importer `takeout`: clips from a Google Takeout export of Google Nest data.

`paths` are the export's archive parts (`.zip`/`.tgz`) or the folder they were unpacked to.
`cameras` (optional) are the camera folder names to keep, such as the Litter Box camera's
serial number; clips of other cameras are skipped. Leave it out to keep every clip.
"""

from collections.abc import Collection, Iterator, Mapping
from pathlib import Path, PurePosixPath
from typing import Any

from catpoop.config import Config, ConfigError
from catpoop.history.archive import archive_clips
from catpoop.history.importer import HistoryClip
from catpoop.history.options import paths_option
from catpoop.registry import DEFAULT, HISTORY_IMPORTER


class TakeoutImporter:
    """Reads every MP4 in the given Takeout archive parts, of the chosen cameras only."""

    def __init__(self, paths: list[Path], cameras: Collection[str] = ()) -> None:
        """Read the archives or folders at `paths`; keep clips under a folder in `cameras`."""
        self.paths = paths
        self.cameras = frozenset(cameras)

    def clips(self) -> Iterator[HistoryClip]:
        """Every clip in every part, in order."""
        for path in self.paths:
            for clip in archive_clips(path, "takeout"):
                if self._wanted(clip):
                    yield clip

    def _wanted(self, clip: HistoryClip) -> bool:
        if not self.cameras:
            return True
        folders = PurePosixPath(clip.origin.split("!", 1)[-1]).parent.parts
        return not self.cameras.isdisjoint(folders)


def _cameras_option(options: Mapping[str, Any]) -> list[str]:
    cameras = options.get("cameras") or []
    if isinstance(cameras, str):
        cameras = [cameras]
    if not all(isinstance(camera, str) and camera for camera in cameras):
        raise ConfigError("history takeout: cameras must be a list of camera folder names")
    return cameras


@DEFAULT.part(HISTORY_IMPORTER, "takeout")
def _create(config: Config, options: Mapping[str, Any]) -> TakeoutImporter:
    return TakeoutImporter(paths_option("takeout", options), _cameras_option(options))
