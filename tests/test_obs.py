import importlib.util
import sys
from pathlib import Path
from unittest.mock import MagicMock


def test_restarting_obs_keeps_overlay_options_added_by_hand(monkeypatch):
    url = "http://127.0.0.1:8765/overlay?lines=1&size=20&source=1&hold=5&position=top"
    saved = []
    obs = MagicMock()
    obs.obs_data_get_string.side_effect = lambda data, key: url if key == "url" else ""
    obs.obs_data_get_int.side_effect = lambda data, key: {"port": 9000, "lines": 3, "size": 40}[key]
    obs.obs_data_get_bool.return_value = False
    obs.obs_data_set_string.side_effect = lambda data, key, value: saved.append(value)
    monkeypatch.setitem(sys.modules, "obspython", obs)
    spec = importlib.util.spec_from_file_location(
        "obs_script", Path(__file__).parents[1] / "obs" / "screen_translator_obs.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    script.script_load(None)
    assert saved == ["http://127.0.0.1:9000/overlay?lines=3&size=40&hold=5&position=top"]
