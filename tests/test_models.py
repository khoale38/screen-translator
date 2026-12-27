import errno
import io
import threading
from collections import namedtuple

import pytest

from screen_translator import models
from screen_translator.models import ModelSpec, NotEnoughSpace, check_space, download

Usage = namedtuple("Usage", "total used free")
GB = 1_000_000_000


@pytest.fixture
def spec(tmp_path, monkeypatch):
    monkeypatch.setenv("SCREEN_TRANSLATOR_HOME", str(tmp_path))
    return ModelSpec("tiny", "Tiny model", "owner/repo", "tiny.gguf", 5 * GB, "0" * 64)


def test_a_download_that_would_fill_the_disk_is_refused(spec, monkeypatch):
    monkeypatch.setattr(models.shutil, "disk_usage", lambda path: Usage(500 * GB, 495 * GB, int(4.7 * GB)))
    with pytest.raises(NotEnoughSpace, match=r"needs 5\.5 GB free and only 4\.7 GB is free"):
        check_space(spec)


def test_a_partial_download_only_needs_room_for_the_rest(spec, monkeypatch):
    with open(spec.path.with_suffix(".gguf.part"), "wb") as part:
        part.truncate(4 * GB)
    monkeypatch.setattr(models.shutil, "disk_usage", lambda path: Usage(500 * GB, 495 * GB, int(1.6 * GB)))
    check_space(spec)
    spec.path.with_suffix(".gguf.part").unlink()
    with pytest.raises(NotEnoughSpace):
        check_space(spec)


def test_running_out_of_space_mid_download_removes_the_partial_file(spec, monkeypatch):
    monkeypatch.setattr(models.shutil, "disk_usage", lambda path: Usage(500 * GB, 400 * GB, 100 * GB))

    class Response(io.BytesIO):
        status = 200

    monkeypatch.setattr(models.urllib.request, "urlopen", lambda request, timeout: Response(b"a" * 4096))
    real_open = open

    class FullDisk:
        def __init__(self, path, mode):
            self.file = real_open(path, mode)

        def write(self, block):
            self.file.write(block[:10])
            raise OSError(errno.ENOSPC, "No space left on device")

        def close(self):
            self.file.close()

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.file.close()

    monkeypatch.setattr(models, "open", FullDisk, raising=False)
    with pytest.raises(NotEnoughSpace, match="filled up"):
        download(spec, lambda done, total: None, threading.Event(), chunk=1024)
    assert not spec.path.with_suffix(".gguf.part").exists()


def test_the_windows_app_keeps_models_in_its_install_folder_and_brings_old_ones_along(tmp_path, monkeypatch):
    from screen_translator import config

    old = tmp_path / "appdata"
    (old / "models").mkdir(parents=True)
    (old / "models" / "a.gguf").write_bytes(b"model")
    (old / "models" / "b.gguf.part").write_bytes(b"half")
    install = tmp_path / "Screen Translator"
    monkeypatch.delenv("SCREEN_TRANSLATOR_HOME", raising=False)
    monkeypatch.setattr(config, "user_data_dir", lambda *a, **k: str(old))
    monkeypatch.setattr(config, "app_dir", lambda: install)
    config.installed_models_dir.cache_clear()
    try:
        assert config.models_dir() == install / "models"
        assert (install / "models" / "a.gguf").read_bytes() == b"model"
        assert (install / "models" / "b.gguf.part").exists()
        assert not (old / "models").exists()
    finally:
        config.installed_models_dir.cache_clear()


def test_a_read_only_install_folder_falls_back_to_app_data(tmp_path, monkeypatch):
    from screen_translator import config

    install = tmp_path / "Program Files"
    install.mkdir()
    (install / "models").write_text("not a folder")
    monkeypatch.delenv("SCREEN_TRANSLATOR_HOME", raising=False)
    monkeypatch.setattr(config, "user_data_dir", lambda *a, **k: str(tmp_path / "appdata"))
    monkeypatch.setattr(config, "app_dir", lambda: install)
    config.installed_models_dir.cache_clear()
    try:
        assert config.models_dir() == tmp_path / "appdata" / "models"
    finally:
        config.installed_models_dir.cache_clear()


def test_an_archive_download_is_unpacked_and_remembered(tmp_path, monkeypatch):
    import io
    import tarfile

    from screen_translator import models

    monkeypatch.setattr(models, "models_dir", lambda: tmp_path)
    payload = io.BytesIO()
    with tarfile.open(fileobj=payload, mode="w:bz2") as archive:
        data = b"weights"
        info = tarfile.TarInfo("pack/model.onnx")
        info.size = len(data)
        archive.addfile(info, io.BytesIO(data))
    spec = models.ModelSpec("pack", "Pack", "", "pack.tar.bz2", len(payload.getvalue()), "", folder="voices", unpack=True)
    spec.path.parent.mkdir(parents=True)
    spec.path.write_bytes(payload.getvalue())
    assert not spec.downloaded
    models.unpack(spec)
    assert spec.downloaded and not spec.path.exists()
    assert (tmp_path / "voices" / "pack" / "model.onnx").read_bytes() == b"weights"


@pytest.mark.parametrize("intact", [True, False])
def test_a_download_closed_before_its_check_is_checked_instead_of_resumed(tmp_path, monkeypatch, intact):
    import hashlib

    monkeypatch.setenv("SCREEN_TRANSLATOR_HOME", str(tmp_path))
    spec = ModelSpec("tiny", "Tiny model", "owner/repo", "tiny.gguf", 4, hashlib.sha256(b"good").hexdigest())
    part = spec.path.with_suffix(".gguf.part")
    part.write_bytes(b"good" if intact else b"evil")
    monkeypatch.setattr(models.urllib.request, "urlopen", lambda *a, **k: pytest.fail("asked for bytes past the end"))
    if intact:
        assert download(spec, lambda *_: None, threading.Event()).read_bytes() == b"good"
    else:
        with pytest.raises(ValueError, match="Checksum"):
            download(spec, lambda *_: None, threading.Event())
    assert not part.exists()
