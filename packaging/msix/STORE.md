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
- Privacy policy URL: https://github.com/Metrix187/voxshift#releases-and-privacy
- Website: https://github.com/Metrix187/voxshift
- Support: https://github.com/Metrix187/voxshift/issues
- Short description: Free, open-source real-time voice changer with live effects, local AI
  voice conversion and a soundboard.
- Description:

  > VoxShift changes your voice in real time for Discord, OBS and games. It is free and open
  > source, and everything runs on your own PC: no account, no subscription, no telemetry.
  >
  > • 20 live voices: robot, demon, deep, chipmunk, radio, telephone, cave, alien, ghost,
  >   auto-tune and more
  > • AI voices from a short recording, converted locally on your GPU, with quality,
  >   smoothing, pitch and formant controls
  > • Soundboard: play your own sounds into your microphone
  > • Hear myself monitoring, global hotkeys and a tray icon
  > • Make your own effect voices as small JSON files
  >
  > To be heard by other apps VoxShift needs a virtual audio cable. It works with the free
  > VB-CABLE driver by VB-Audio (vb-audio.com/Cable), which you install separately; then
  > choose "CABLE Output" as the microphone in Discord, OBS or your game.
  >
  > AI voices need a DirectX 12 graphics card and a one-time download of about 820 MB.
  > Only convert to voices you have permission to use.

- System requirements: Windows 10 version 2004 or later, x64; DirectX 12 GPU recommended.
- Screenshots: at least one at 1366x768 or larger.
- Age rating questionnaire: no violence, sexual content, gambling or user-to-user
  communication inside the app; it does not share the user's location or personal data.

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
