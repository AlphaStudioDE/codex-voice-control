# Codex Voice Control verification

## Beta 4 settings window

The redesign keeps the existing settings format, desktop overlay, tray controls and audio engine. The following checks ran locally on Windows x64, with the interactive window on a private test desktop.

- **Geometry** covered 66 interface locales. Each pass checked four sections in the compact and sidebar views and one combined view in the two-panel layout. The 594 cases ran at the default widths, at 390 pixels and at the corresponding minimum width with Tk scaling set to 150%. The checks measured widget bounds and requested label widths. They do not evaluate translation quality.
- **Navigation** covered changes made in the phrase editor, switching views before saving, forward and reverse keyboard navigation and a simulated write failure in a narrow window. The draft and error message remained visible after the failed save.
- **Motion and audio** covered the preview position, the disabled state for muted events and waveforms derived from the bundled chimes. The panel received simulated audio levels for all four overlay states. Closing and reopening settings twelve times left only the main panel animation timer running.
- **Regression tests** passed in both source directories. The suite contains 50 tests. The settings previews in the guides show the actual window with sample data.

Run [the settings matrix](app/tests/windows_settings_matrix.py) from the project environment to repeat the geometry checks. [Build instructions](BUILD.md) cover the remaining checks.

## Beta 4 Windows package

The first build from a clean environment stopped at the Windows UI Automation check. The wheel for `comtypes` creates the `comtypes.gen` package on first use. Importing the client before compilation made this package available to Nuitka without bundling generated wrappers from the build machine. The second build passed the startup check.

Verified the extracted installer against 1,026 build files, the model checksums, license files and bilingual guides. The executable created its shortcut in a test directory, registered nine MCP tools, rejected two invalid requests and passed 12 synthetic audio cases in Polish and English. The installer is unsigned.

An in-place Windows upgrade also completed successfully. The registered version and running panel matched Beta 4. Both existing preference files retained their checksums. The desktop, Start menu and sign-in shortcuts pointed to the updated executable. The scheduled listener remained idle. This upgrade check did not start a live voice session.

SHA-256 of the public installer `Codex.Voice.Control.Setup.exe` is `d27425d9df221eadda0452b9943f07424e3cba8cb463114fdbca9056adafddfe`.

The results below describe the preceding Beta 3 review and its specific build. Its installer checksum applies only to Beta 3.

## Codex Voice Control · 0.1.0 Beta 3

Windows x64 release candidate, December 2026. The review covers the application at the Beta 2 baseline, the changes in this working tree, and the offline Windows build.

## Findings and changes

| Area | Finding | Change |
| --- | --- | --- |
| Window detection | A disappearing window could yield a nonpositive process ID. Seven logged failures followed that pattern. | Ignore invalid IDs before process lookup. Reject window handles whose owner has changed. Check both desktop process names. |
| Windows compatibility | Ten other historical errors involved COM bindings, including type library mismatches and a missing module. | Build bindings for the local machine. Bundle the comtypes runtime and exercise Windows UI Automation before packaging. |
| Unwanted activation | Prompted recognition on synthetic noise sometimes produced fragments of commands. A delayed or missing connection confirmation could also lead to a second start request. | Require a whole phrase, speech evidence and confidence for start. Discard delayed audio and issue at most one start request per accepted command. Keep stop recognition more permissive. |
| Background sound | Steady noise from the first audio frame could hide a phrase. Quiet English speech could produce a transcript that repeated the configured vocabulary. | Estimate a steady background from the first 240 ms while keeping the leading audio. On a long decoder loop, retry once without prompts. Require the exact same start phrase and the usual speech checks. |
| Readback | A manual reconnect, a changed target, an interrupted turn or a stale result could conflict with an automatic return. | Confirm the voice transition, check the thread and turn, cancel on a competing call and limit the wait to 20 minutes. Do not send a replay request to a renamed or ambiguous chat. |
| Status and privacy | The overlay inferred connection state by parsing the listener log. The log included configured phrases and notification text. | Use a per-session Windows event. Timestamp and rotate logs. Record matched command numbers and the device name. Historical files and the MCP queue may still contain private text. |
| Settings | The wheel could silently change a closed language selector. Loading chats shared a worker with pause and resume. | Route the wheel to the form, separate workers, keep unsaved edits across layouts and prevent saving a known missing chat. |
| Rendering | Building full four-channel intermediate images for each glow and stroke increased the cost of a frame. | Blend the channels separately using a single temporary plane. Keep the existing curves, transparency and subpixel sampling. |
| Upgrade | Stopping the listener during installation could leave it stopped until sign-in. | Restore an active, enabled, matching scheduled listener. Leave a paused or disabled one alone. |
| Optional MCP | The current SDK dispatches synchronous actions to worker threads. UI Automation requires thread-local initialization. | Enter and leave COM on the worker for text entry and button invocation. Exercise both validation paths without sending input to any window. |
| Packaging | Only one of the model files was checked. The earlier third-party notices described older versions. | Pin runtime dependencies, check four Whisper assets plus the Silero model and verify hashes of bundled notices and sources. |
| Compiled startup | The SoXR extension depended on the stable Python ABI library. The standalone compiler included only the version-specific Python DLL. The first binary failed the startup gate. | Package the matching Python ABI loader and additional C++ runtime DLL from the build interpreter. Check the actual binary before creating the installer. |

## Checks

- 46 automated tests, including a simulated wake, suspend, return, readback and stop cycle. The suite also covers malformed RPC results, stale handles, cancellation, command filtering, packaging checks, settings, sound cues and local MCP.
- A separate Windows test desktop exercised 594 section changes across 66 locales and three layouts. The measured controls stayed inside their parents. The Polish interface was also inspected at 456 pixels wide.
- A hidden settings window was created and destroyed 40 times with 480 section switches. The Tk image count settled at 47, with no pending callbacks or child windows after each measured close.
- A direct comparison of 192 frames over eight widths from 96 to 3840 pixels produced identical RGBA bytes before and after the rendering change. On this host the median CPU-side frame generation at 1920 pixels went from 34.81 ms to 8.68 ms. At 3840 pixels it went from 59.84 ms to 16.56 ms. The two implementations ran in alternating order during a build. These figures exclude compositing on the Windows desktop.
- Synthetic Polish and English audio produced seven expected positive results. Eleven other utterances and four silence or noise fixtures caused no command. A separate stereo test exercised the CPU-only runtime at 48 kHz, with the quieter speech in the second channel.
- The [noise matrix](app/tests/windows_audio_matrix.py) uses eight synthetic Polish and English utterances at three signal levels, both immediately and after eight seconds of background audio. The first run missed six of the 24 expected commands. The revised detector and decoder recognized all 24, including every stop, and ignored all 24 control samples. These fixtures informed the fixes. Their results describe these specific regression cases only.
- An extra stereo fixture added two hum frequencies, noise and an impulse 150 ms after opening the stream. The original background estimate broke on that impulse. Using the six quietest of the first eight frames recovered all seven commands. The 15 other sentences, including sentences containing parts of the configured phrases, produced no commands.
- A read-only check on the installed Codex app server returned the current named chats. On this host, a second app-server instance reported a live turn as interrupted with no completion time. Readback keeps this case separate from an interruption with a completion time.
- Runtime dependencies passed `uv pip check`. The source passed Ruff and `git diff --check`. The [build instructions](BUILD.md) describe how to reproduce the Windows checks.

## Windows package

The local candidate is `Codex Voice Control 0.1.0-beta.3 Setup.exe`, 223,151,292 bytes. Its SHA-256 digest is `f2cec80f804b261541654aad64821b1f3ee8e121600cf580643d3d19b00e80db`. It is unsigned.

The archive passed its integrity test. All 1,026 packaged application files matched their build outputs. The model, speech detector, CPU library, bundled terms, source archives, two guides and screenshots passed their respective checks. The installer skips the optional ASIO backend. The build also picks up the British spelling `LICENCE` and supplies the Tokenizers license omitted by its Python wheel.

In a separate extraction directory, the compiled application reported its version, enumerated audio devices, initialized Windows UI Automation and created a working shortcut with its own icon. MCP registered all nine tools. Empty text and button requests returned the expected validation errors. The binary passed 12 synthetic audio cases with seven command matches and five rejections. Neither the system microphone nor voice chat was started. The installer was unpacked for these checks, so the results do not cover actual Windows setup, account registration or removal.

## Scope of verification

The old logs cannot establish the exact cause of the earlier unsolicited connections. Speech detection cannot distinguish the owner from a nearby person or a media recording saying the same phrase. More restrictive thresholds can also reject very short or quiet commands.

The round trip uses simulated Codex controls. No real voice message was sent and no personal chat was activated. The tests do not certify every Windows build, microphone, DPI, account, translation or spoken language. Automatic readback still depends on the desktop app exposing the expected Polish or English controls. When a safe target cannot be established, the app may leave the answer in text.

Before public release, validate the actual installer upgrade and rollback on a spare Windows account, run a live voice cycle on a named test chat, check sign-in and unplug/replug behavior, and test a long session with real background audio. The project remains an independent MIT application with separate [third-party notices](THIRD_PARTY_NOTICES.md).
