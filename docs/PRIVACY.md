# VoxShift privacy policy

*Last updated: December 18, 2026*

This policy covers VoxShift for Windows, both the installer from GitHub and the Microsoft Store version, published by Slateweir Works.

**The short version:** VoxShift collects nothing. There's no account, no analytics, no telemetry and no ads. Your voice is processed on your own PC and VoxShift never sends it anywhere.

## Your microphone

VoxShift uses your microphone to change your voice while it runs. The sound is processed in memory, a few milliseconds at a time, and played straight to the output you pick: the virtual microphone (so Discord, OBS or a game can hear it) or your speakers when "Hear myself" is on. The live voice is not recorded, not saved and not sent over the internet.

You can turn VoxShift's microphone access off at any time in Windows Settings > Privacy & security > Microphone.

## Recordings you choose to make

"New AI voice" builds a voice from a short clip. You either pick an audio file or record 10 seconds with your microphone.

- When you save the voice, VoxShift keeps a copy of that clip in its data folder (`%APPDATA%\VoxShift\references`) so the AI voice can use it. It stays on your PC.
- Deleting the voice in VoxShift deletes that copy too.
- A 10-second recording is held in a temporary folder only until you save the voice or close the dialog, then deleted.

Only make AI voices from recordings of people who have agreed to it.

## The soundboard

The soundboard plays sound files from a folder you choose and mixes them into your microphone. VoxShift only reads those files.

## Files VoxShift keeps on your PC

- Settings, your own voices and their clips, and error logs, in `%APPDATA%\VoxShift`.
- The AI voice model (about 820 MB), once you download it.

In the Microsoft Store version, Windows keeps the files VoxShift creates inside the app's own package folder and removes them when you uninstall it.

## When VoxShift goes online

Only when you ask it to:

- **AI voice download.** When you confirm it, VoxShift downloads the AI voice pack from the project's GitHub releases (github.com/Metrix187/voxshift). Like any download, GitHub sees your IP address and basic request details, under GitHub's privacy statement.
- **Virtual microphone.** In the Store version, "Get VB-CABLE" only opens vb-audio.com in your browser. The installer version from GitHub can also download the VB-CABLE driver from vb-audio.com if you leave that option checked. VB-Audio's own terms apply there.

VoxShift makes no other connections. It doesn't check for updates on its own, and the Microsoft Store handles updates for the Store version.

## Diagnostics

"Copy diagnostics" (or `voxshift-cli doctor`) builds a plain-text report: your VoxShift and Windows versions, audio device names, where the voice is going, and a short level test of your microphone and the virtual cable. It goes to your clipboard only. Nothing is sent unless you paste it somewhere yourself, and if you paste it into a GitHub issue, it becomes public there.

## Children

VoxShift collects no personal information from anyone, children included.

## Changes

If this policy changes, the new version is posted here with a new date.

## Contact

Questions go to the project's issue tracker: https://github.com/Metrix187/voxshift/issues
