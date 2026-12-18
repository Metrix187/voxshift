"""Microsoft Store (MSIX) packaging and the app's behaviour when it runs packaged."""
import importlib.util
import xml.dom.minidom
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("build_msix", ROOT / "packaging" / "build_msix.py")
build_msix = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_msix)


@pytest.mark.parametrize("version,expected", [("0.3.1", "1.3.1.0"), ("0.10.0", "1.10.0.0"), ("1.2", "2.2.0.0")])
def test_store_version_never_starts_with_zero_and_ends_in_zero(version, expected):
    assert build_msix.store_version(version) == expected


def test_manifest_is_filled_in_and_well_formed():
    text = build_msix.render_manifest("0.3.1", "Slateweir.VoxShift", 'CN=1234 & "Co"', "Slateweir Works")
    assert "{" not in text.split("-->", 1)[1]  # every placeholder replaced
    doc = xml.dom.minidom.parseString(text)
    identity = doc.getElementsByTagName("Identity")[0]
    assert identity.getAttribute("Name") == "Slateweir.VoxShift"
    assert identity.getAttribute("Publisher") == 'CN=1234 & "Co"'  # escaped in the file, intact when read
    assert identity.getAttribute("Version") == "1.3.1.0"
    assert doc.getElementsByTagName("PublisherDisplayName")[0].firstChild.data == "Slateweir Works"
    apps = {a.getAttribute("Id"): a.getAttribute("Executable") for a in doc.getElementsByTagName("Application")}
    assert apps == {"VoxShift": "VoxShift.exe"}  # the Store refuses a hidden second app
    assert all(v.getAttribute("AppListEntry") != "none" for v in doc.getElementsByTagName("uap:VisualElements"))
    aliases = [e.getAttribute("Executable") for e in doc.getElementsByTagName("uap5:Extension")
               if e.getAttribute("Category") == "windows.appExecutionAlias"]
    assert aliases == ["voxshift-cli.exe"]


def test_this_process_is_not_packaged():
    from voxshift import paths
    assert paths.package_family_name() is None and not paths.PACKAGED
    assert paths.shown(paths.log_dir()) == paths.log_dir()


def test_packaged_paths_point_into_the_package_folder(monkeypatch, tmp_path):
    from voxshift import paths
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setattr(paths, "package_family_name", lambda: "Slateweir.VoxShift_abc123")
    cache = tmp_path / "Local" / "Packages" / "Slateweir.VoxShift_abc123" / "LocalCache"
    (cache / "Roaming" / "VoxShift" / "logs").mkdir(parents=True)  # created by the packaged app
    assert paths.shown(tmp_path / "Roaming" / "VoxShift" / "logs") == cache / "Roaming" / "VoxShift" / "logs"
    # an installer copy already had this folder: Windows keeps using the real one
    assert paths.shown(tmp_path / "Local" / "VoxShift" / "models") == tmp_path / "Local" / "VoxShift" / "models"
    assert paths.shown(tmp_path / "elsewhere") == tmp_path / "elsewhere"


def test_packaged_app_never_downloads_or_runs_the_driver_setup(monkeypatch):
    from voxshift import paths
    from voxshift.audio import cable
    monkeypatch.setattr(paths, "PACKAGED", True)
    monkeypatch.setattr(cable.urllib.request, "urlretrieve", lambda *a: pytest.fail("must not download"))
    with pytest.raises(RuntimeError, match="vb-audio.com"):
        cable.install_vbcable()


def test_packaged_app_leaves_the_run_key_alone(monkeypatch):
    import winreg

    from voxshift import paths, winsys
    monkeypatch.setattr(paths, "PACKAGED", True)
    monkeypatch.setattr(winreg, "OpenKey", lambda *a, **k: pytest.fail("must not touch the registry"))
    winsys.set_autostart(True)
    assert winsys.get_autostart() is False
