from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest


TEST_APP_NAME = "Screen Translator Installer Test"
TEST_APP_ID = "{8B60AC53-54D8-4DAE-97FA-7E0E9C50D226}"


def _iscc() -> Path | None:
    found = shutil.which("ISCC.exe")
    if found:
        return Path(found)
    program_files = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    candidate = program_files / "Inno Setup 6" / "ISCC.exe"
    return candidate if candidate.is_file() else None


def _compile(iscc: Path, script: Path, version: str) -> Path:
    result = subprocess.run(
        [str(iscc), f"/DAppVersion={version}", str(script)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return script.parents[2] / "dist" / f"ScreenTranslator-{version}-windows-x64-setup.exe"


def _run_setup(setup: Path, dest: Path, log: Path, env: dict[str, str], *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            str(setup),
            "/VERYSILENT",
            "/SUPPRESSMSGBOXES",
            "/NORESTART",
            "/CURRENTUSER",
            f"/DIR={dest}",
            f"/LOG={log}",
            *extra,
        ],
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


def _uninstall_entries() -> list[tuple[str, str]]:
    import winreg

    entries = []
    root = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, root) as uninstall:
        for index in range(winreg.QueryInfoKey(uninstall)[0]):
            key_name = winreg.EnumKey(uninstall, index)
            if key_name.casefold() != f"{TEST_APP_ID}_is1".casefold():
                continue
            with winreg.OpenKey(uninstall, key_name) as key:
                entries.append((winreg.QueryValueEx(key, "DisplayName")[0], winreg.QueryValueEx(key, "DisplayVersion")[0]))
    return entries


def _wait_until_removed(app_dir: Path, start_menu_link: Path, desktop_link: Path) -> None:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if not app_dir.exists() and not start_menu_link.exists() and not desktop_link.exists() and not _uninstall_entries():
            return
        time.sleep(0.2)
    pytest.fail("uninstaller effects did not finish before the 30 second deadline")


@pytest.mark.skipif(sys.platform != "win32" or os.environ.get("ST_INSTALLER") != "1",
                    reason="installs a stand-in app for this Windows user; set ST_INSTALLER=1 to run it")
def test_installer_fresh_upgrade_and_uninstall(tmp_path):
    iscc = _iscc()
    assert iscc, "Inno Setup 6 (ISCC.exe) is not installed"

    project = Path(__file__).resolve().parents[1]
    packaging = tmp_path / "packaging"
    windows = packaging / "windows"
    icons = packaging / "icons"
    dist_source = tmp_path / "dist" / "screen-translator"
    windows.mkdir(parents=True)
    icons.mkdir(parents=True)
    dist_source.mkdir(parents=True)

    installer_text = (project / "packaging" / "windows" / "installer.iss").read_text(encoding="utf-8")
    guid_line = "AppId={{FC62DF0D-17E4-42FA-B18A-4424038C2862}"
    assert installer_text.count(guid_line) == 1
    installer_text = installer_text.replace(guid_line, f"AppId={{{TEST_APP_ID}")
    assert installer_text.count("Screen Translator") >= 1
    installer_text = installer_text.replace("Screen Translator", TEST_APP_NAME)
    assert guid_line not in installer_text
    assert "FC62DF0D-17E4-42FA-B18A-4424038C2862" not in installer_text
    assert "Screen Translator" not in installer_text
    assert TEST_APP_NAME in installer_text
    script = windows / "installer.iss"
    script.write_text(installer_text, encoding="utf-8")
    shutil.copy2(project / "LICENSE", tmp_path / "LICENSE")
    shutil.copy2(project / "packaging" / "icons" / "icon.ico", icons / "icon.ico")

    system_exe = Path(os.environ["WINDIR"]) / "System32" / "where.exe"
    assert system_exe.is_file()
    app_exe = dist_source / "screen-translator.exe"
    shutil.copy2(system_exe, app_exe)
    (dist_source / "_internal").mkdir()
    (dist_source / "_internal" / "payload.txt").write_text("first package", encoding="utf-8")
    (dist_source / "_internal" / "dropped.dll").write_text("only in the first package", encoding="utf-8")

    setup_v1 = _compile(iscc, script, "1.0.0")
    install_dir = tmp_path / "installed"
    settings_dir = tmp_path / "settings"
    settings_dir.mkdir()
    settings_file = settings_dir / "settings.json"
    settings_file.write_text("user settings", encoding="utf-8")
    env = os.environ.copy()
    env["SCREEN_TRANSLATOR_HOME"] = str(settings_dir)

    setup = _run_setup(setup_v1, install_dir, tmp_path / "install-v1.log", env)
    assert setup.returncode == 0, setup.stdout + setup.stderr
    assert (install_dir / "screen-translator.exe").is_file()
    assert (install_dir / "_internal" / "payload.txt").read_text(encoding="utf-8") == "first package"
    start_menu_link = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / f"{TEST_APP_NAME}.lnk"
    desktop_link = Path(os.environ["USERPROFILE"]) / "Desktop" / f"{TEST_APP_NAME}.lnk"
    assert start_menu_link.is_file()
    assert not desktop_link.exists()
    assert _uninstall_entries() == [(TEST_APP_NAME, "1.0.0")]
    log = (tmp_path / "install-v1.log").read_text(encoding="utf-8", errors="replace")
    assert "Installation process succeeded" in log and "-- Run entry --" not in log

    models = install_dir / "models"
    models.mkdir()
    (models / "downloaded-model.gguf").write_bytes(b"user model")
    (dist_source / "_internal" / "payload.txt").write_text("second package", encoding="utf-8")
    (dist_source / "_internal" / "dropped.dll").unlink()
    setup_v2 = _compile(iscc, script, "2.0.0")
    upgrade = _run_setup(setup_v2, install_dir, tmp_path / "install-v2.log", env, "/TASKS=desktopicon")
    assert upgrade.returncode == 0, upgrade.stdout + upgrade.stderr
    assert (install_dir / "_internal" / "payload.txt").read_text(encoding="utf-8") == "second package"
    assert not (install_dir / "_internal" / "dropped.dll").exists()
    assert (models / "downloaded-model.gguf").read_bytes() == b"user model"
    assert desktop_link.is_file()
    assert _uninstall_entries() == [(TEST_APP_NAME, "2.0.0")]

    uninstaller = install_dir / "unins000.exe"
    assert uninstaller.is_file()
    uninstall = subprocess.run(
        [str(uninstaller), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/LOG={tmp_path / 'uninstall.log'}"],
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert uninstall.returncode == 0, uninstall.stdout + uninstall.stderr
    _wait_until_removed(install_dir, start_menu_link, desktop_link)
    assert not models.exists()
    assert settings_file.read_text(encoding="utf-8") == "user settings"
