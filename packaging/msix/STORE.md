# Microsoft Store submission

The Store package is `VoxShift-<version>-store.msix`, built by `packaging/build_msix.py`
and kept as the artifact `VoxShift-<version>-store-msix` by the Release workflow.
The Store signs it; nothing here needs a certificate.

## Once, after the developer account exists

1. Partner Center > Apps and games > New product > MSIX or PWA app > reserve **VoxShift**.
2. Product management > Product identity gives three values. Save them as repository
   variables (Settings > Secrets and variables > Actions > Variables):

   | variable | Partner Center field |
   |---|---|
   | `MSIX_IDENTITY_NAME` | Package/Identity/Name |
   | `MSIX_PUBLISHER` | Package/Identity/Publisher (`CN=...`) |
   | `MSIX_PUBLISHER_DISPLAY_NAME` | Package/Properties/PublisherDisplayName |

3. Run the Release workflow and download the `...-store-msix` artifact. Without the
   variables the package carries a test identity and the Store rejects it.

## Every submission

**Packages:** upload the `.msix`. The package version is the app version with the first
number raised by one (0.3.1 is 1.3.1.0), because the Store does not accept a leading 0.

**Restricted capability `runFullTrust`, justification:**

> VoxShift is a classic Win32 desktop application (Python, packaged with PyInstaller). It
> needs full trust to capture the microphone and play to audio endpoints through WASAPI in
> real time, to register global hotkeys, to show a notification-area icon, and to run AI
> voice conversion on the GPU through DirectML.

**Notes for certification:**

> VoxShift changes the user's voice in real time. Other apps (Discord, OBS, games) pick the
> changed voice up through a virtual audio cable. VoxShift works with the free VB-CABLE
> driver by VB-Audio (https://vb-audio.com/Cable/), which is a separate third-party
> product. This package does not contain, download or install that driver and never asks
> for administrator rights: if no virtual cable is present, the app explains this and
> offers to open VB-Audio's website in the browser. Without the driver every feature can
> still be tested with "Hear myself", which plays the changed voice on the speakers.
> The AI voices download a one-time voice model (about 820 MB) from the project's GitHub
> releases after the user confirms; all processing happens on the device. No account is
> needed and nothing is collected.

**Listing**

- Category: Music (or Utilities & tools). Price: free.
- Privacy policy URL: https://github.com/Metrix187/voxshift/blob/main/docs/PRIVACY.md
- Website: https://github.com/Metrix187/voxshift
- Support: https://github.com/Metrix187/voxshift/issues
- Additional license terms: GPL-3.0, https://github.com/Metrix187/voxshift/blob/main/LICENSE
- Copyright: © 2026 Slateweir Works
- Short description: Free, open-source real-time voice changer for Discord, OBS and games,
  with live effects, local AI voices and a soundboard.
- Description (the driver dependency goes first, as Store policy 10.2.4 asks):

  > VoxShift needs a virtual audio cable to be heard by other apps. It works with the free
  > VB-CABLE driver by VB-Audio (vb-audio.com/Cable), which you install separately. After
  > that, pick "CABLE Output" as your microphone in Discord, OBS or your game.
  >
  > VoxShift changes your voice in real time. It's free and open source, and everything runs
  > on your own PC: no account, no subscription, no telemetry, no ads.
  >
  > • 20 live voices: robot, demon, deep, chipmunk, male to female, female to male, radio,
  >   telephone, megaphone, cave, alien, ghost, auto-tune and more
  > • AI voices from a short clip or a 10-second recording, converted on your own GPU, with
  >   quality, smoothing, pitch and formant controls
  > • A soundboard that plays your own sounds into your microphone
  > • Hear myself monitoring, global hotkeys and a tray icon
  > • A warning when other apps can't hear you, with one-click fixes and a diagnostics report
  > • Make your own effect voices as small JSON files
  >
  > AI voices need a DirectX 12 graphics card and a one-time download of about 820 MB.
  > Only make AI voices from people who have agreed to it.
  >
  > Source code and help: github.com/Metrix187/voxshift

- Product features (one per line): 20 real-time voice effects · Local AI voice conversion on
  any DirectX 12 GPU · Create an AI voice from a 10-second recording · Pitch, formant,
  quality and smoothing controls for AI voices · Soundboard that plays into your mic · Hear
  myself monitoring · Global hotkeys and tray icon · Routing warnings and one-click fixes ·
  Works with Discord, OBS and games through VB-CABLE · No account, no telemetry, no ads ·
  Free and open source (GPL-3.0)
- Search terms (up to 7): voice changer, voice modulator, AI voice changer, Discord voice
  changer, soundboard, real-time voice, streaming voice
- System requirements: Windows 10 version 2004 or later, x64; DirectX 12 GPU recommended.
- Screenshots (1366x768 or larger): `docs/screenshot-voices.png`, `docs/screenshot-ai-voice.png`.
- Age rating questionnaire: an app, not a game, browser or social app. No violence, blood,
  fear, sexual content, nudity, crude humor, strong language, drugs, alcohol, tobacco or
  gambling. No user-to-user communication or content sharing inside the app (the voice goes
  to other apps, VoxShift has no chat). Does not share location or collect personal
  information. No purchases. No unrestricted internet access.

## Testing a packaged install

Installing an unsigned package needs Windows' Developer Mode:
`Add-AppxPackage -Register build\msix\layout\AppxManifest.xml`, and afterwards
`Get-AppxPackage VoxShiftTest.VoxShift | Remove-AppxPackage`.

Checked this way on 2026-12-17 (Windows 11, test identity, version 0.3.1): the window and
`voxshift-cli` start, Windows grants the microphone on first use without a prompt, audio
reaches the virtual cable, the global hotkey works, the app quits through its named event,
the AI voice pack downloads and an AI voice converts on DirectML, and the driver download
is refused. Not checked: the tray icon by eye, "Start with Windows" (the startup task is
registered, disabled by default) and updating one Store version over another.

A packaged copy sees files an installer copy left in `%APPDATA%\VoxShift` and
`%LOCALAPPDATA%\VoxShift` and keeps writing there; only what it newly creates goes to
`%LOCALAPPDATA%\Packages\<family>\LocalCache`.
