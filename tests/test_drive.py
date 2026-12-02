import zipfile
from pathlib import Path

import pytest

from catpoop.config import Config, ConfigError
from catpoop.history.drive import DriveImporter
from catpoop.history.rclone_folder import RcloneFolder
from catpoop.registry import DEFAULT, HISTORY_IMPORTER

CAT = "Takeout/Nest/camera/structure.s/LITTERBOX/video/2026-09-13"
DOOR = "Takeout/Nest/camera/structure.s/FRONTDOOR/video/2026-09-13"


class FakeFolder:
    def __init__(self, parts: dict[str, list[str]]) -> None:
        self.parts = parts
        self.downloaded: list[str] = []

    def names(self) -> list[str]:
        return list(self.parts)

    def download(self, name: str, to: Path) -> None:
        self.downloaded.append(name)
        with zipfile.ZipFile(to, "w") as archive:
            for member in self.parts[name]:
                archive.writestr(member, b"x")


def test_downloads_each_part_keeps_chosen_cameras_then_deletes_it(tmp_path):
    folder = FakeFolder(
        {
            "takeout-1-001.zip": [f"{CAT}/a.mp4", f"{DOOR}/b.mp4"],
            "takeout-1-002.zip": [f"{CAT}/c.mp4"],
            "notes.txt": [],
        }
    )
    importer = DriveImporter(folder, tmp_path / "downloads", cameras={"LITTERBOX"})
    clips = [clip.name for clip in importer.clips()]
    assert clips == ["a.mp4", "c.mp4"]
    assert folder.downloaded == ["takeout-1-001.zip", "takeout-1-002.zip"]
    assert sorted(p.name for p in (tmp_path / "downloads").iterdir()) == ["done.txt"]


def test_a_part_is_deleted_only_after_its_clips_are_read(tmp_path):
    folder = FakeFolder({"takeout-1-001.zip": [f"{CAT}/a.mp4"]})
    clips = DriveImporter(folder, tmp_path).clips()
    next(clips)
    assert (tmp_path / "takeout-1-001.zip").exists()
    assert list(clips) == []
    assert not (tmp_path / "takeout-1-001.zip").exists()


def test_parts_already_done_are_skipped_on_the_next_run(tmp_path):
    folder = FakeFolder({"takeout-1-001.zip": [f"{CAT}/a.mp4"]})
    assert len(list(DriveImporter(folder, tmp_path).clips())) == 1
    folder.parts["takeout-1-002.zip"] = []
    folder.downloaded.clear()
    list(DriveImporter(folder, tmp_path).clips())
    assert folder.downloaded == ["takeout-1-002.zip"]


def test_a_part_that_stops_halfway_is_downloaded_again(tmp_path):
    folder = FakeFolder({"takeout-1-001.zip": [f"{CAT}/a.mp4", f"{CAT}/b.mp4"]})
    clips = DriveImporter(folder, tmp_path).clips()
    next(clips)
    list(DriveImporter(folder, tmp_path).clips())
    assert folder.downloaded == ["takeout-1-001.zip", "takeout-1-001.zip"]


def test_registered_with_remote_and_cameras(tmp_path):
    config = Config.model_validate(
        {
            "parts": dict.fromkeys(
                ["camera", "detector", "event_rules", "event_log", "presence", "communications"],
                "fake",
            ),
            "paths": {"private_data_store": str(tmp_path)},
        }
    )
    options = {"remote": "gdrive:Takeout", "cameras": ["LITTERBOX"]}
    made = DEFAULT.create(HISTORY_IMPORTER, "drive", config, options)
    assert isinstance(made, DriveImporter)
    assert isinstance(made.folder, RcloneFolder)
    assert made.folder.remote == "gdrive:Takeout"
    assert made.cameras == frozenset({"LITTERBOX"})
    assert made.downloads == tmp_path / "history" / "downloads" / "drive"
    with pytest.raises(ConfigError, match="remote"):
        DEFAULT.create(HISTORY_IMPORTER, "drive", config, {})
