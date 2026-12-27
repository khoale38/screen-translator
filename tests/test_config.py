import json
import sys
from pathlib import Path

import pytest

from screen_translator.config import SettingsStore


@pytest.mark.parametrize("damaged", ["[]", "null", '{"region": {"left": 0.1}}', '{"online_key": "key",'])
def test_damaged_settings_start_with_defaults_and_are_kept_aside(tmp_path, damaged):
    path = tmp_path / "settings.json"
    path.write_text(damaged, encoding="utf-8")
    store = SettingsStore(path)
    assert store.settings.target_lang == "en"
    store.update({"target_lang": "ja"})
    assert (tmp_path / "settings.damaged.json").read_text(encoding="utf-8") == damaged


def test_a_save_that_fails_half_way_leaves_the_old_settings(tmp_path, monkeypatch):
    store = SettingsStore(tmp_path / "settings.json")
    store.update({"online_key": "key"})
    write = Path.write_text

    def full_disk(self, text, **kwargs):
        write(self, text[:40], **kwargs)
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_text", full_disk)
    with pytest.raises(OSError):
        store.update({"notes": "a film"})
    assert json.loads(store.path.read_text(encoding="utf-8"))["online_key"] == "key"


@pytest.mark.skipif(sys.platform == "win32", reason="Windows keeps the folder's own permissions")
def test_only_this_user_can_read_the_saved_settings(tmp_path):
    store = SettingsStore(tmp_path / "settings.json")
    (tmp_path / "settings.tmp").touch(mode=0o644)
    store.update({"online_key": "key"})
    assert store.path.stat().st_mode & 0o077 == 0
