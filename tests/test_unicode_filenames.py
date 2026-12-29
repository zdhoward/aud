import shutil
import wave
from pathlib import Path
from zipfile import ZipFile

import pytest

from aud import Dir

TRACKS = ["Straße (Mix) #1.wav", "台北 夜曲 [live] & 雨.wav"]


@pytest.fixture
def unicode_dir(tmp_path: Path, mock_assets: Path) -> Path:
    directory = tmp_path / "音樂 demos"
    directory.mkdir()
    shutil.copy(mock_assets / "bloop.wav", directory / TRACKS[0])
    shutil.copy(mock_assets / "song.wav", directory / TRACKS[1])
    (directory / "錄音 notes.txt").touch()
    return directory


def test_select_unicode_filenames(unicode_dir):
    assert Dir(unicode_dir, extensions=["wav"]).get_all() == TRACKS
    assert Dir(unicode_dir, allowlist=[TRACKS[1]]).get_all() == [TRACKS[1]]
    assert Dir(unicode_dir, extensions=["wav"], denylist=[TRACKS[0]]).get_all() == [TRACKS[1]]


def test_rename_unicode_tracks(unicode_dir):
    tracks = Dir(unicode_dir, extensions=["wav"])
    tracks.name_upper()
    assert tracks.get_all() == ["STRASSE (MIX) #1.wav", "台北 夜曲 [LIVE] & 雨.wav"]
    assert sorted(p.name for p in unicode_dir.glob("*.wav")) == tracks.get_all()

    tracks.name_replace_spaces("_")
    assert tracks.get_all() == ["STRASSE_(MIX)_#1.wav", "台北_夜曲_[LIVE]_&_雨.wav"]

    tracks.name_iterate(zerofill=2, separator=" - ")
    assert tracks.get_all() == ["01 - STRASSE_(MIX)_#1.wav", "02 - 台北_夜曲_[LIVE]_&_雨.wav"]
    assert (unicode_dir / "錄音 notes.txt").exists()


def test_zip_preserves_unicode_member_names_and_contents(unicode_dir):
    archive = unicode_dir / "混音 tracks.zip"
    Dir(unicode_dir, extensions=["wav"]).archive_zip(archive)

    with ZipFile(archive) as z:
        assert sorted(z.namelist()) == TRACKS
        for name in TRACKS:
            assert z.read(name) == (unicode_dir / name).read_bytes()


def test_unicode_paths_survive_lossless_round_trip(unicode_dir):
    output = unicode_dir / "還原 tracks"
    tracks = Dir(unicode_dir, extensions=["wav"])
    tracks.convert_to_flac()
    assert tracks.get_all() == ["Straße (Mix) #1.flac", "台北 夜曲 [live] & 雨.flac"]
    tracks.convert_format("wav", output_directory=output)

    assert sorted(p.name for p in output.iterdir()) == TRACKS
    for name in TRACKS:
        with wave.open(str(unicode_dir / name)) as source, wave.open(str(output / name)) as result:
            assert result.getparams() == source.getparams()
            assert result.readframes(result.getnframes()) == source.readframes(source.getnframes())
