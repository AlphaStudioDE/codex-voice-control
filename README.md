# Codex Voice Control

[Polski](README.pl.md) · [Beta 4 release notes](https://github.com/AlphaStudioDE/codex-voice-control/releases/tag/v0.1.0-beta.4) · [Download for Windows x64](https://github.com/AlphaStudioDE/codex-voice-control/releases/download/v0.1.0-beta.4/Codex.Voice.Control.Setup.exe)

![Layered blue and violet voice waveform](assets/voice-wave.png)

**Keep Codex voice within reach without keeping a voice chat open all day.**

Codex Voice Control is an independent Windows companion built to help you conserve your Codex usage allowance. It listens locally for your chosen phrases, so you can open a voice chat when you need it and close it with a spoken command. Desktop voice is billed by time from the same usage budget as Codex tasks. Keeping the connection closed between conversations reduces the time spent in voice. The model that handles your work has its own token rates. [OpenAI usage and pricing](https://learn.chatgpt.com/docs/pricing#how-much-does-voice-cost)

## Talk when you need to

- **Your phrases, your language.** Set several phrases to start and end a voice chat. Choose the interface language and speech recognition language separately.
- **The chat you want.** Use your most recently opened chat or pick a specific conversation.
- **A waveform you can click through.** The thin overlay responds to voice activity and leaves the controls underneath accessible.
- **Distinct sound cues.** Choose sounds for connection, disconnection and finished replies. Optional MCP notifications can tell you when a background task is ready.

## Settings

![Settings in the two-panel layout](assets/settings-en.png)

Use the three icons at the top right to switch between two panels, a sidebar and the default compact view. Hover over an icon to see its name. In the compact and sidebar views, **Ctrl+Tab** and **Ctrl+Shift+Tab** move between sections. Your edits stay in place when you switch views. An asterisk in the title marks unsaved changes. Press **Ctrl+S** to save.

In **Sounds**, press play beside an event to preview its chime. The small waveform shows the built-in chime’s volume over time. A marker moves across it during playback.

[Watch the eight-second sound preview](https://github.com/AlphaStudioDE/codex-voice-control/releases/download/v0.1.0-beta.4/Settings.pl.mp4) · [Compact view](assets/compact-pl.png) · [Sidebar](assets/sidebar-pl.png) · [Verification report](AUDIT.md)

## Automatic readback

**Automatic readback is enabled by default.** When Codex starts working on a spoken request, Codex Voice Control disconnects voice while Codex continues the task. When the answer is ready, the app reconnects in the same chat and asks Codex to read the answer aloud again.

Turn it off in **Settings → Target chat**. Your stop phrase also cancels a pending reconnection. Automatic readback supports the English and Polish Codex desktop interfaces.

Readback checks the chat ID, title and turn. Starting another call, changing the target, interrupting the task or waiting more than 20 minutes cancels the return. When the app cannot confirm the disconnection, it leaves voice control to you. The replay request uses Codex like any other message.

## Local voice controls

The tray menu lets you pause listening independently of the overlay. A start phrase must match a complete utterance and pass local speech and confidence checks. Each accepted command sends at most one start request. If the connection cue is missing, check the chat before repeating the phrase. The stop phrase has a more permissive threshold.

The diagnostic log records the time, the matched command number and the input device. The listener does not log the recognized text or the contents of MCP notifications. Older logs can still contain private information. Review them before sharing.

## Getting started

1. If the app is not installed yet, download the **Windows x64 installer** from [GitHub Releases](https://github.com/AlphaStudioDE/codex-voice-control/releases). You need a microphone and the Codex desktop app with voice chat available on your account.
2. Open **Codex Voice Control** from the desktop shortcut. In the system tray, open **Settings**, choose your phrases and enable listening.
3. Say your start phrase and wait for the connection cue. Say your stop phrase when you finish. For the Polish defaults, use **“Friday, jesteś?”** and **“bez odbioru”**.

The installer includes the local speech model. The panel opens after installation and starts again at Windows sign-in.

## Beta status

Beta 4 is an unsigned Windows prerelease. The [release page](https://github.com/AlphaStudioDE/codex-voice-control/releases/tag/v0.1.0-beta.4) includes the installer and its SHA-256 checksum. The update preserves saved phrases and preferences. [See what changed since Beta 2](RELEASE-NOTES.md).

We verified that a Windows scheduled task can open the selected Codex chat without a Codex entry in `PATH`. The desktop app must expose voice chat in that conversation for the spoken start phrase to connect.

Codex Voice Control is an independent AlphaStudioDE project.

[MIT License](LICENSE) · [Third-party notices and source](THIRD_PARTY_NOTICES.md)

## Develop from source

The application code is in [app/](app/) and is available under the [MIT License](LICENSE). Issues and pull requests are welcome. For bug reports, include the Windows and Codex versions, reproduction steps and any relevant logs with private details removed.

On Windows x64 with `uv` installed, open PowerShell in the repository and run:

```powershell
cd app
.\Przygotuj.cmd
.\.venv\Scripts\pythonw.exe .\windowed.pyw panel
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Setup installs the Python dependencies and downloads the local speech model. The panel opens in the Windows system tray. For packaging prerequisites and commands, see [Building the installer](BUILD.md).
