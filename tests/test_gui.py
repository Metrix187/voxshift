"""Desktop app lifecycle (real Tk window; audio, tray and hotkeys stubbed out)."""
import pytest

tk = pytest.importorskip("tkinter")


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    from voxshift import gui, winsys

    class NoEvent:  # don't touch the named events a running VoxShift may own
        QUIT = SHOW = ""

        def __init__(self, name):
            pass

        def is_set(self):
            return False

    monkeypatch.setattr(winsys, "NamedEvent", NoEvent)
    for name in ("restart_engine", "register_hotkeys", "_start_tray", "_first_run"):
        monkeypatch.setattr(gui.App, name, lambda self: None)
    for attempt in range(3):  # a second Tk() in one process sometimes fails to find init.tcl on Windows
        try:
            root = tk.Tk()
            break
        except tk.TclError as e:
            if attempt == 2:
                pytest.skip(f"no display: {e}")
    root.withdraw()
    return gui.App(root)


def test_tray_quit_during_tick_is_clean(app):
    # the tray's Quit is marshalled through the UI queue and runs inside _tick;
    # _tick must not touch the (now destroyed) window afterwards
    app.call_soon(app.quit)
    app._tick()
    assert app._closing
    with pytest.raises(tk.TclError):
        app.root.winfo_exists()
    app.quit()  # a second request (hotkey, installer) is a harmless no-op


CABLE_IN, CABLE_OUT = "CABLE Input (VB-Audio Virtual Cable)", "CABLE Output (VB-Audio Virtual Cable)"
SPEAKERS = "Speakers (Realtek(R) Audio)"


@pytest.fixture
def routed(app, monkeypatch):
    """The app with a fake running engine; returns a function that points its output at a device."""
    import sounddevice as sd

    from voxshift import gui
    from voxshift.audio.cable import Cable

    class Engine:
        output_device = 0

    names = {}
    monkeypatch.setattr(sd, "query_devices", lambda i=None: {"name": names["out"]})
    monkeypatch.setattr(gui, "find_cables", lambda api=None: [Cable("VB-CABLE", CABLE_IN, CABLE_OUT)])
    monkeypatch.setattr(gui, "default_device_name", lambda kind, api=None: names["default"])
    app.engine = Engine()
    app.root.deiconify()  # winfo_ismapped needs a mapped window
    app.root.update()

    def route(out, default=SPEAKERS):
        names.update(out=out, default=default)
        app._routing_banner()
        app.root.update()
        return bool(app.banner.winfo_ismapped())
    yield route
    app.engine = None
    app.quit()


def test_banner_when_the_voice_misses_the_virtual_microphone(routed, app):
    assert routed(SPEAKERS)
    assert SPEAKERS in app.banner_text.cget("text")
    assert app.banner_btn.cget("text") == "Use virtual microphone"
    app.banner_btn.invoke()  # restart_engine is stubbed: only the setting changes
    assert app.s.output_device == "virtual"
    assert not routed(CABLE_IN)


def test_banner_when_windows_plays_everything_into_the_cable(routed, app):
    assert routed(CABLE_IN, default=CABLE_IN)
    assert app.banner_btn.cget("text") == "Open sound settings"
    assert not routed(CABLE_IN, default=SPEAKERS)


def test_copy_diagnostics_fills_the_clipboard(app, monkeypatch):
    from voxshift import diagnostics, gui
    shown = []
    monkeypatch.setattr(diagnostics, "report", lambda s, api: "devices...\n\nproblems found:\n  * muted\n\ninput devices:")
    monkeypatch.setattr(gui.messagebox, "showinfo", lambda title, text: shown.append(text))
    app.copy_diagnostics()
    assert app.root.clipboard_get().startswith("devices...")
    assert "* muted" in shown[0] and "input devices" not in shown[0]
    app.quit()


def test_store_version_sends_the_user_to_vb_audio_instead_of_installing(app, monkeypatch):
    from voxshift import gui
    opened = []
    monkeypatch.setattr(gui, "PACKAGED", True)
    monkeypatch.setattr(gui.messagebox, "askokcancel", lambda *a, **k: True)
    monkeypatch.setattr(gui.os, "startfile", opened.append, raising=False)
    monkeypatch.setattr(gui, "install_vbcable", lambda **k: pytest.fail("must not install a driver"))
    app.install_cable()
    assert opened == [gui.VBCABLE_PAGE]
    app.quit()


def test_new_ai_voice_deletes_its_temp_recording(app, tmp_path, monkeypatch):
    """The 10 s clip is only kept as the saved voice's own copy, never left in the temp folder."""
    from voxshift import gui
    rec = tmp_path / "voxshift-rec-test"
    rec.mkdir()
    (rec / "recording.wav").write_bytes(b"RIFF")
    saved = []
    monkeypatch.setattr(gui, "create_ai_voice", lambda name, ref: saved.append(ref) or "my-x")
    monkeypatch.setattr(gui.App, "refresh_voices", lambda self, select=None: None)
    dlg = gui.NewAIVoiceDialog(app)
    dlg._rec_dir = rec
    dlg._recorded(rec / "recording.wav")
    dlg.name.insert(0, "Me")
    dlg.create()
    assert saved == [str(rec / "recording.wav")]
    assert not rec.exists()


def test_closing_the_dialog_deletes_an_unused_recording(app, tmp_path):
    from voxshift import gui
    rec = tmp_path / "voxshift-rec-test"
    rec.mkdir()
    dlg = gui.NewAIVoiceDialog(app)
    dlg._rec_dir = rec
    dlg._recorded(rec / "recording.wav")
    dlg.destroy()
    assert not rec.exists()
